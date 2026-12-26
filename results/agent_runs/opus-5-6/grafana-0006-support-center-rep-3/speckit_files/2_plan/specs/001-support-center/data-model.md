# Data Model: Support Center

Times are Unix seconds (`BIGINT`). `org_id = 0` means instance-wide. Tables are created by `pkg/services/sqlstore/migrations/support_center_mig.go` regardless of the toggle. For the reasons behind the design see [research.md](./research.md) R1, R10 and R11.

## `support_bundle`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40) | Unique. Random UUID |
| `org_id` | bigint | Owner |
| `scope` | varchar(16) | `org` or `instance` |
| `state` | varchar(16) | `pending`, `complete`, `error`, `timeout` |
| `pending_slot` | smallint null | 1 to 3 while an org bundle is pending, otherwise null |
| `creator_login` | varchar(190) | For display |
| `creator_id` | varchar(190) | Typed identity, for example `user:12` |
| `requester_org_id` | bigint | Org used by connectivity in an instance-wide bundle |
| `collectors` | text | JSON array of requested UIDs |
| `recipe_run_uid` | varchar(40) null | |
| `encrypted` | bool | Set when `public_keys` was in use |
| `created_at`, `expires_at` | bigint | `expires_at` = creation + 72 h |
| `size` | bigint | Archive bytes |
| `files` | mediumtext null | JSON index `[{path, size, kind}]`; null when encrypted |
| `content` | longblob null | `tar.gz`, or its `age` encryption. Never selected by list queries |
| `lock_seq` | bigint | Incremented to serialise link creation |

**Indexes**: unique (`uid`); unique (`org_id`, `pending_slot`); (`org_id`, `created_at`); (`expires_at`).

**Rules**
- `scope = 'instance'` exactly when `org_id = 0`.
- Effective expiry = the later of `expires_at` and the latest expiry among active links. It is computed on read, so revoking the last link past 72 h ends access at once.
- An expired bundle is treated as non-existent everywhere, before cleanup.
- Archives over 32 MB are refused and the bundle ends in `error`.

**States**

```text
pending ──build ok──────────▶ complete
   ├─────build failed───────▶ error
   └─────20 min elapsed─────▶ timeout
```

Every transition is `UPDATE … WHERE uid = ? AND state = 'pending'` and clears `pending_slot`. No affected row means the bundle was deleted or timed out, and the result is discarded. A pending bundle cannot be deleted by a user; the other states can.

### Bundles in `kv_store`

Entries in namespace `supportbundle` (org 0) are shown as `scope = instance`, `org_id = 0`. They support list, download, delete and expiry. The viewer and share links are not offered because their files were stored without the new redaction. With the toggle off this store is used as today, and rows in `support_bundle` are not reachable but still expire.

## `support_bundle_share`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40) | Unique. Identifies the link in APIs and audit lines |
| `bundle_uid` | varchar(40) | |
| `org_id` | bigint | Copied from the bundle |
| `token_hash` | varchar(64) | Unique. Lower-case hex SHA-256 of the token text |
| `label` | varchar(100) | May be empty |
| `creator_login`, `creator_id` | varchar(190) | |
| `created_at`, `expires_at` | bigint | Fixed at creation |
| `revoked_at` | bigint null | |
| `download_count` | bigint | Archive downloads |
| `last_download_at` | bigint null | |

**Indexes**: unique (`uid`); unique (`token_hash`); (`bundle_uid`); (`org_id`).

**Rules**
- Active: `revoked_at IS NULL AND expires_at > now`, the bundle exists, is complete and unencrypted, and `share_links_enabled` is on.
- At most 3 active per bundle, checked after locking the bundle row.
- `expires_at - created_at` ≤ `share_link_ttl` ≤ 168 h.
- Downloads use `SET download_count = download_count + 1` and touch no other state column.
- Deleting a bundle deletes its links in the same transaction.

## `support_recipe_run`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40) | Unique |
| `org_id` | bigint | Target; 0 for the instance |
| `requester_org_id` | bigint | Applier's current org |
| `recipe_id`, `title` | varchar(190) | |
| `recipe` | mediumtext | Canonical signed `recipe` object |
| `key_id` | varchar(16) | |
| `publisher_type` | varchar(16) | `builtin`, `instance`, `org` |
| `publisher_name` | varchar(100) | As shown when applied |
| `applied_by_login`, `applied_by_id` | varchar(190) | |
| `applied_at` | bigint | |
| `levels` | text | JSON `[{logger, level, endsAt}]` |
| `levels_end_at` | bigint | Latest `endsAt`, 0 if none |
| `stopped_at` | bigint null | |
| `stopped_by_login` | varchar(190) null | |
| `bundle_state` | varchar(16) | `none`, `scheduled`, `running`, `complete`, `failed` |
| `bundle_due_at` | bigint | 0 if none |
| `bundle_uid` | varchar(40) null | |
| `bundle_error` | varchar(255) null | Reason code and short text, no internal error |
| `share_state` | varchar(16) | `none`, `requested`, `available`, `revealed`, `unavailable` |

**Indexes**: unique (`uid`); (`org_id`, `applied_at`); (`levels_end_at`); (`bundle_state`, `bundle_due_at`).

**States**

```text
bundle_state: scheduled ──claim──▶ running ──▶ complete
                  │                   └──────▶ failed
                  └─permission lost, limit reached for 30 min─▶ failed

share_state:  requested ──bundle complete──▶ available ──reveal──▶ revealed
                  └──sharing off, encrypted, permission lost, bundle failed──▶ unavailable
```

The state shown on the card is derived: `active` while a level change is in force, `scheduled` or `running` while the bundle is, otherwise `finished` or `failed`; `stopped` when `stopped_at` is set.

**Rules**
- A level change is in force when `stopped_at IS NULL AND endsAt > now` and the replica did not see the run on its first poll.
- **Stop now** sets `stopped_at` only; `bundle_state` is unchanged.
- Runs are deleted 30 days after their last activity.

## `support_publisher`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | Always > 0 |
| `key_id` | varchar(16) | Derived by the server |
| `public_key` | varchar(64) | Base64 of the raw 32-byte key |
| `name` | varchar(100) | |
| `name_normalized` | varchar(190) | Used for conflict checks |
| `created_by_login` | varchar(190) | |
| `created_at` | bigint | |

**Indexes**: unique (`org_id`, `key_id`); unique (`org_id`, `name_normalized`).

**Rules**: key and name must not match a built-in or instance publisher. Built-in and instance publishers are never stored here.

## In-memory structures

| Structure | Package | Content |
|---|---|---|
| Log ring | `pkg/infra/log` | Rendered line, time, level, logger, attributed org or none |
| Level snapshot | `pkg/infra/log` | Logger → list of (org or instance, level, deadline). Replaced as a whole |
| Secret set | `supportbundles/redact` | Known secrets and their encodings for one bundle. Discarded after the build |

## Org deletion

A renderer per table is registered with `orgdelete.Registrar`, so all rows go in the org deletion transaction. Running builds find no row to update and discard their result. Level changes end at the next poll, within 15 seconds.

## Retention

| Data | Removed |
|---|---|
| Expired bundles and their links | Hourly |
| Revoked or expired links of live bundles | With the bundle |
| Recipe runs | 30 days after last activity |
| `kv_store` bundles | Hourly once expired |
