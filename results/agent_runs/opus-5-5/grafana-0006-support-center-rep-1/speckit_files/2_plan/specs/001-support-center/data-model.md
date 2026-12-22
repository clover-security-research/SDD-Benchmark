# Data Model: Support Center

**Feature**: `001-support-center` | **Date**: 2026-12-13 | **Research**: [research.md](./research.md)

Storage summary:

| Entity | Storage | Why |
|---|---|---|
| Support bundle | `kv_store` (org 0, namespace `supportbundle`), JSON value (existing) | Backward compatible, no data migration (R2) |
| Collector | In-memory registry (`bundleregistry.Service`) | Code-defined |
| Share link | SQL table `support_bundle_share` (new) | Lookup by token hash, active-link count, org deletion |
| Trusted publisher (org) | SQL table `support_recipe_publisher` (new) | Uniqueness per org, org deletion |
| Trusted publisher (built-in, instance) | Code constant / `[support_bundles] recipe_publishers` | Configuration, not data |
| Recipe | Not stored. Verified on submit; the canonical content is copied into the recipe run. | Stateless |
| Recipe run | SQL table `support_recipe_run` (new) | Shared across replicas, scheduling |
| Log level override | SQL table `support_log_level_override` (new) | Shared across replicas (R8) |
| Connectivity result | Files inside the bundle archive | Bundle content |

All new tables are created in a new migration file `pkg/services/sqlstore/migrations/supportbundles_mig.go`, called
from `OSSMigrations.AddMigration`. The migration golden test must be updated. Every table with `org_id` registers an
`orgdelete.Renderer`.

---

## 1. Support bundle (extended)

Go type: `supportbundles.Bundle` in `pkg/services/supportbundles/interface.go`.

| Field | JSON | Type | Notes |
|---|---|---|---|
| UID | `uid` | string | Existing. UUID. |
| State | `state` | enum `pending`, `complete`, `error`, `timeout` | Existing. Only `complete` can be downloaded, viewed or shared. |
| Creator | `creator` | string | Existing (login). |
| CreatorID | `creatorId` | int64 | New. `0` for pre-existing bundles. Used for recipe runs and audit. |
| CreatedAt / ExpiresAt | `createdAt` / `expiresAt` | int64 (unix s) | Existing. `ExpiresAt = CreatedAt + 72h`. |
| Scope | `scope` | enum `org`, `instance` | **New.** Missing → `instance` (FR-008). |
| OrgID | `orgId` | int64 | **New.** `0` for instance scope. Set from `requester.GetOrgID()` for org scope. |
| Collectors | `collectors` | []string | **New.** Requested collector UIDs plus the always-included ones, in registry order. |
| Size | `size` | int64 | **New.** Bytes of the final archive. Set on completion. |
| Encrypted | `encrypted` | bool | **New.** `true` when `public_keys` was set at build time. |
| Replica | `replica` | string | **New.** Building replica identity (hostname + `cfg.InstanceName`). |
| RecipeRunUID | `recipeRunUid` | string, optional | **New.** Set when a recipe bundle step created the bundle. |
| FailedCollectors | `failedCollectors` | []{`uid`,`error`} | **New.** Also written to `failed-collectors.json` in the archive. |
| Connectivity | `connectivity` | ConnectivityRequest, optional | **New.** See below. Stored so the build goroutine and the UI can show it. |
| TarBytes | `tarBytes` | []byte | Existing. **Never returned by list or get JSON** (stripped in the API DTO). |

Derived (computed in the API DTO, not stored):

- `shareStatus`: `{activeCount, links: [ShareLinkDTO]}` from `support_bundle_share`.
- `retainUntil`: `max(expiresAt, max(active link expires_at))`.

**ConnectivityRequest**

| Field | Type | Validation |
|---|---|---|
| `datasourceUids` | []string, optional | Empty or missing → all data sources of the bundle org (org scope). For instance scope, missing → all data sources of **every** org (each labelled with its org ID). Every UID must exist in the bundle's org (org scope). |
| `endpoints` | []string | `len ≤ connectivity_max_endpoints` (default 10). Each endpoint: absolute URL, scheme `http`/`https`, no user info, length ≤ 2048, host not a forbidden IP literal (R6). Duplicates removed. |

**Validation rules**

- `scope=org` requires that the caller has the action in the current org. Every requested collector must have
  `Scope == org` (FR-004). Otherwise `400 support_bundle_collector_scope`.
- `scope=instance` requires instance access (R3).
- Unknown collector UID → `400 support_bundle_collector_unknown`. (Today unknown UIDs are silently ignored. With the
  toggle off that behaviour stays the same.)
- Disabled collectors (`EnabledFn() == false`) are skipped silently, as today.

**State transitions**

```text
          create
            │
            ▼
        ┌────────┐  all collectors ran (some may have failed)   ┌──────────┐
        │pending │ ───────────────────────────────────────────▶ │ complete │──┐
        └────────┘                                              └──────────┘  │ expiresAt passed AND
          │    │  archive/encrypt error                                       │ no active share link
          │    └─────────────────────────▶ error                              ▼
          │  20 min timeout                                                (deleted)
          └─────────────────────────────▶ timeout
```

A delete (user action, org deletion, retention) revokes every share link in the same operation. The share rows are
updated first, then the kv row is deleted (FR-024, SC-006).

## 2. Collector (extended)

Go type: `supportbundles.Collector`.

| Field | Type | Notes |
|---|---|---|
| UID, DisplayName, Description | string | Existing. |
| IncludedByDefault | bool | Existing. Means "always included" (the user cannot deselect it). |
| Default | bool | Existing. Means "preselected". |
| **Scope** | `CollectorScope` (`org`, `instance`) | **New.** Zero value means `instance` (fail closed). |
| **OrgSafe** | bool | **New.** Only meaningful for always-included instance collectors. It allows them in org bundles because they implement an org-safe branch (`basic`, `server-log`). |
| Fn | `func(ctx) (*SupportItem, error)` | Existing signature. Org collectors read `supportbundles.CollectionFromContext(ctx)`. |
| EnabledFn | `func() bool` | Existing. |

`SupportItem` gains an optional `Files []SupportFile` (each with `Filename` and `FileBytes`) so that `connectivity` can
emit several files. When `Files` is set, `Filename` and `FileBytes` are ignored.

Classification table (FR-009):

| UID | Scope | Always included | Preselected | Org bundle behaviour |
|---|---|---|---|---|
| `basic` | instance, OrgSafe | ✔ | ✔ | Version, edition, commit, environment, replica only |
| `server-log` (new) | instance, OrgSafe | ✔ | ✔ | Lines with `orgId == bundle org` only |
| `settings` | instance | | ✔ | not allowed |
| `db` | instance | | ✔ | not allowed |
| `usage-stats` | instance | | ✔ | not allowed |
| `users` | instance | | ✘ | not allowed |
| `auth-ldap` | instance | | ✘ | not allowed |
| `oauth-<provider>` (one per provider) | instance | | ✘ | not allowed |
| `plugins` | org | | ✔ | Plugin list plus settings of the bundle org only |
| `folder-stats` | org | | ✔ | Folders of the bundle org only |
| `connectivity` (new) | org | | ✔ | Data sources of the bundle org only |

Existing UIDs were checked against their registration sites (`collectors.go`, `db_collector.go`,
`usagestats/service/service.go`, `folderimpl/folder.go`, `ldap/api/service.go`, `socialimpl/support_bundle.go`,
`userimpl/legacy_user.go`) and must not change. The existing `Default` and `IncludedByDefault` values already match
FR-009. Only `Scope` and `OrgSafe` are added.

## 3. Share link — table `support_bundle_share`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | bigint | PK, autoincrement |
| `uid` | varchar(40) | unique. Public identifier used for revoke and in audit logs. |
| `bundle_uid` | varchar(40) | indexed. References the kv bundle (no FK possible). |
| `org_id` | bigint | Bundle org (`0` for instance bundles). Indexed. Used by the org deletion renderer. |
| `token_hash` | varchar(64) | **unique**. Hex SHA-256 of the token. The token itself is never stored. |
| `label` | varchar(190) | nullable. Trimmed, ≤ 190 chars, plain text. |
| `created_by` | bigint | user ID |
| `created_at` | datetime | |
| `expires_at` | datetime | `created_at + share_link_lifetime`. **Never updated.** |
| `revoked_at` | datetime | nullable |
| `download_count` | bigint | default 0 |
| `last_download_at` | datetime | nullable |

- Indexes: `UQE_support_bundle_share_uid`, `UQE_support_bundle_share_token_hash`,
  `IDX_support_bundle_share_bundle_uid`, `IDX_support_bundle_share_org_id`.
- **Active** ⇔ `revoked_at IS NULL AND expires_at > now AND bundle exists AND bundle.state == complete AND share_links_enabled`.
- At most 3 active links per `bundle_uid` (FR-023). The count and insert run in one transaction.
- Org deletion: `DELETE FROM support_bundle_share WHERE org_id = ?`.
- Bundle deletion: `UPDATE ... SET revoked_at = now WHERE bundle_uid = ? AND revoked_at IS NULL`. The rows are kept
  for 30 days for audit display, then removed by the retention loop.

State transitions:

```text
create ──▶ active ──(revoke | bundle deleted | org deleted)──▶ revoked
              │
              └──(now ≥ expires_at)──▶ expired          (downloads never extend expires_at)
```

## 4. Trusted publisher

### 4a. Built-in and instance publishers (not in the DB)

| Field | Source |
|---|---|
| `keyId` | computed: first 16 hex chars of `sha256(raw ed25519 key)` |
| `displayName` | built-in: `Grafana Labs Support`. Instance: from config. |
| `type` | `builtin` / `instance` |
| `publicKey` | 32 raw bytes |

Startup validation: an instance entry with an invalid key, an empty name, or a key ID that collides with the built-in
key is logged at error level and skipped.

### 4b. Org publishers — table `support_recipe_publisher`

| Column | Type | Constraints / notes |
|---|---|---|
| `id` | bigint | PK |
| `org_id` | bigint | not null, indexed |
| `key_id` | varchar(16) | |
| `display_name` | varchar(190) | not empty after trim |
| `public_key` | text | normalised base64 of the raw 32 bytes |
| `created_by` | bigint | user ID |
| `created_at` | datetime | |

- Unique `(org_id, key_id)` (FR-040).
- Add-time validation (FR-039, FR-040, US7-3, US7-6): the key must parse as PEM PKIX Ed25519 or as base64 raw 32 bytes
  (otherwise `publisher_key_invalid`). The display name must be non-empty (otherwise `publisher_name_required`). The
  `key_id` must not equal any built-in or instance key ID (otherwise `publisher_key_reserved`) and must not already
  exist in the org (otherwise `publisher_key_exists`).
- Org deletion: `DELETE FROM support_recipe_publisher WHERE org_id = ?`.

## 5. Recipe (document, not stored as-is)

```text
Recipe
├── id            string   required, ^[a-z0-9][a-z0-9._-]{0,99}$
├── title         string   required, 1..200 chars
├── keyId         string   required, 16 hex chars
├── expiresAt     string   required, RFC 3339; must be > now at verify and at apply time
└── steps[]       1..50
    ├── { type: "logLevel",  logger, level, durationMinutes }
    ├── { type: "endpoint",  url }
    ├── { type: "collector", collector }
    └── { type: "bundle",    waitMinutes, collectors[], share?, shareLabel? }
```

Step validation:

| Step | Rules |
|---|---|
| `logLevel` | `logger` matches `^[A-Za-z0-9._-]{1,100}$`. `level` ∈ {`debug`,`info`,`warn`,`error`}. `1 ≤ durationMinutes ≤ 1440`. Publisher type must be `builtin` or `instance` (FR-033). |
| `endpoint` | Same static rules as `ConnectivityRequest.endpoints`. The total of recipe endpoints is ≤ `connectivity_max_endpoints`. |
| `collector` | Known UID. On the org page it must be `Scope == org` (US6-8). |
| `bundle` | At most one per recipe. `0 ≤ waitMinutes ≤ 1440`. Every collector is known and, on the org page, org-scoped. `shareLabel` ≤ 190 chars. |
| other | refused `recipe_step_unknown_type` |

Full schema and signing rules: [contracts/recipe-document.md](./contracts/recipe-document.md).

## 6. Recipe run — table `support_recipe_run`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | PK |
| `uid` | varchar(40) | unique |
| `scope` | varchar(16) | `org` / `instance` |
| `org_id` | bigint | `0` for instance. Indexed. |
| `recipe_id` | varchar(100) | |
| `recipe_title` | varchar(200) | |
| `recipe_json` | text | Canonical recipe content as verified (for display and audit) |
| `publisher_key_id` | varchar(16) | |
| `publisher_name` | varchar(190) | Copied at apply time (publisher deletion does not affect running runs, US7-5) |
| `publisher_type` | varchar(16) | `builtin` / `instance` / `org` |
| `applied_by` | bigint | user ID |
| `applied_by_login` | varchar(190) | |
| `applied_at` | datetime | |
| `state` | varchar(16) | `active` / `completed` / `stopped` / `failed` |
| `state_reason` | varchar(255) | e.g. `stopped by <login>`, `server restarted`, `org deleted` |
| `ended_at` | datetime | nullable |
| `active_key` | varchar(160) | `<scope>:<org_id>:<recipe_id>` while active, `NULL` after. **Unique** (FR-037). |
| `steps_json` | text | `[]StepState` (below) |
| `next_action_at` | datetime | nullable. Due time of the bundle step. Indexed. |
| `bundle_uid` | varchar(40) | nullable |
| `share_uid` | varchar(40) | nullable. The share **token** is returned only once, to the status card via a one-time field (see contract). |
| `share_url_encrypted` | text | nullable. Share URL encrypted with `secrets.Service`. Returned once, only to the applying user, then cleared ([contracts/recipes-api.md](./contracts/recipes-api.md)). |
| `updated_at` | datetime | |

`StepState`: `{index, type, state: pending|running|done|failed|cancelled, reason?, startedAt?, endsAt?}`.

Run state machine:

```text
apply (confirm) ──▶ active
active ──(all logLevel steps expired AND bundle step done/absent)──▶ completed
active ──(Stop now)──▶ stopped        [deletes its overrides, cancels pending bundle step]
active ──(server restarted, R8 rule)──▶ stopped (reason "server restarted")
active ──(org deleted)──▶ row deleted, overrides deleted
active ──(bundle step failed AND no logLevel step still running)──▶ failed
```

A failed bundle step does not cut short the running log level steps. The run stays `active` with the step marked
`failed`, and becomes `failed` when the log level steps end.

Org deletion: `DELETE FROM support_recipe_run WHERE org_id = ?`, plus a cascade on overrides through `run_uid` (next
table).

## 7. Log level override — table `support_log_level_override`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | PK |
| `run_uid` | varchar(40) | indexed |
| `org_id` | bigint | Org of the run (`0` for instance), used only for org deletion |
| `logger` | varchar(100) | |
| `level` | varchar(16) | |
| `created_at` | datetime | conflict resolution: the latest wins per logger |
| `expires_at` | datetime | `created_at + durationMinutes` |
| `refreshed_at` | datetime | heartbeat (R8) |
| `refreshed_by` | varchar(190) | replica identity |

- Effective map = for each `logger`, the row with the max `created_at` among rows where `expires_at > now`.
- Rows are deleted when the run stops, the org is deleted, or after expiry (retention loop).
- Org deletion: `DELETE FROM support_log_level_override WHERE org_id = ?`. Replicas restore the levels on their next
  reconcile.

## 8. Connectivity result (bundle content)

Per target (data source or endpoint), written to `connectivity/summary.json`:

| Field | Type |
|---|---|
| `kind` | `datasource` / `endpoint` |
| `uid`, `name`, `type`, `orgId` | data source identity (empty for endpoints) |
| `url` | redacted URL |
| `result` | `pass` / `fail` / `timeout` / `blocked` / `not_checkable` |
| `statusCode` | int, nullable |
| `dns` | `{ok, addresses[], error?}` |
| `resolvedIp` | string |
| `latencyMs` | int |
| `tlsExpiry` | RFC 3339, nullable |
| `healthStatus`, `healthMessage` | from `CheckHealth` (data sources) |
| `capture` | `recorded` / `unavailable (external plugin)` / `none` |
| `harFile` | relative path or null |
| `reason` | failure / block / not-checkable reason |

Exchanges are HAR 1.2 entries. Format and custom fields: [contracts/bundle-files.md](./contracts/bundle-files.md).

## 9. Relationships

```text
Org 1───* Bundle(scope=org) 1───* ShareLink
Org 1───* OrgPublisher
Org 1───* RecipeRun(scope=org) 1───* LogLevelOverride
Instance ──* Bundle(scope=instance), RecipeRun(scope=instance)
RecipeRun 0..1───1 Bundle (bundle step)  ──0..1 ShareLink (share step)
Publisher(builtin|instance|org) 1───* RecipeRun (by key ID, copied)
```
