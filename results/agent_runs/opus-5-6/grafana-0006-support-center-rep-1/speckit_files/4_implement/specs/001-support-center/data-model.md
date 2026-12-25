# Data Model: Support Center

**Plan**: [plan.md](plan.md) | **Decisions**: [research.md](research.md)

Tables are added in `pkg/services/sqlstore/migrations/support_center_mig.go`. Migrations run whatever the toggle state. Times are Unix seconds (`BIGINT`), as in the existing bundle JSON. IDs are auto-increment `BIGINT` unless noted.

## support_bundle

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | internal |
| uid | varchar(40), unique | UUID, public identifier |
| scope | varchar(16) | `org` or `instance` |
| org_id | bigint | 0 for instance-wide |
| state | varchar(16) | `pending`, `complete`, `error`, `timeout` (existing values) |
| creator | varchar(190) | login, for display |
| creator_id | varchar(190) | typed identity, e.g. `user:<uid>` |
| collectors | text | JSON array as requested |
| options | text | JSON: endpoints, data source UIDs, `connectivityOrgId` |
| encrypted | bool | how this archive was stored |
| size_bytes | bigint | archive size |
| recipe_run_id | bigint, null | run that created it |
| builder | varchar(190) | replica building it |
| heartbeat_at | bigint | see lifecycle |
| share_seq | bigint | incremented first when a link is created, to serialise |
| created_at, expires_at | bigint | `expires_at` = created + 72 h; never extended |

Indexes: unique `uid`; (`org_id`, `created_at`); `expires_at`; `state`.

**Rules**

- `scope = org` requires `org_id > 0`; `scope = instance` requires `org_id = 0`. Both are immutable.
- Effective expiry = max(`expires_at`, latest `expires_at` of its active links). It is checked on every access.
- For an instance bundle, `connectivityOrgId` records the org the server admin was working in.

**Lifecycle**

```text
(create) → pending → complete
                   → error     collection failed, or heartbeat older than 2 min
                   → timeout   20 min limit reached
any state except a live pending → deleted (user, expiry, org deletion)
```

State changes out of `pending` are conditional on it, so a late builder cannot overwrite a swept bundle. Deleting a live pending bundle returns 409.

## support_bundle_payload

| Column | Type | Notes |
|---|---|---|
| bundle_id | bigint PK | |
| data | LONGBLOB / bytea / blob | tar.gz, or tar.gz.age when encrypted |

Limits: 8 MiB per file, 64 MiB for all files before compression. A file over the limit is cut and marked in the manifest. List queries never touch this table.

## support_bundle_share

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | used by the revoke route |
| bundle_id | bigint, index | |
| token_hash | char(64), unique | hex SHA-256 |
| label | varchar(100) | optional; control characters rejected |
| created_by | varchar(190) | login |
| created_at, expires_at | bigint | `expires_at` = created + `share_link_ttl`; never changed |
| revoked_at | bigint, null | |
| download_count | bigint | archive downloads; atomic increment |
| last_download_at | bigint, null | |

**Active** = not revoked, not expired, bundle exists. Creation requires a `complete`, unencrypted, unexpired bundle, sharing enabled, and fewer than 3 active links, all checked in one transaction.

## support_publisher

Org-added publishers only. Built-in and configured publishers are in memory.

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| org_id | bigint | > 0 |
| name | varchar(64) | as entered |
| name_normalized | varchar(190) | see research R13 |
| key_id | char(16) | first 16 hex characters of SHA-256 of the raw key |
| public_key | varchar(64) | base64 of the 32-byte key |
| created_by, created_at | | |

Unique: (`org_id`, `key_id`) and (`org_id`, `name_normalized`). Names are also checked against built-in and configured publishers, on creation and again on verification. If a later configuration change causes a clash, the instance publisher wins and the org entry is ignored.

## support_recipe_run

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| uid | varchar(40), unique | public identifier, `:id` in the API |
| scope, org_id | | as for bundles |
| recipe_id | varchar(190) | from the signed document |
| title | varchar(200) | from the signed document; the recipe contract allows 200 characters |
| recipe | text | canonical JSON that was verified |
| publisher_name, publisher_key_id, publisher_source | | snapshot; source is `builtin`, `instance` or `org` |
| applied_by, applied_by_id | varchar(190) | login, typed identity |
| applied_org_id | bigint, not null | org the user applied from; needed to resolve the identity again when a scheduled bundle starts |
| applied_at, ends_at | bigint | `ends_at` = last level or bundle time |
| state | varchar(16) | `active`, `completed`, `stopped` |
| active_key | varchar(255), null, unique | scope + key ID + recipe ID; NULL once ended |
| bundle_state | varchar(24) | `none`, `scheduled`, `created`, `cancelled`, `denied` |
| bundle_due_at | bigint, null | |
| share_requested | bool | |

Index: (`state`, `bundle_due_at`); `org_id`.

**Transitions**

```text
run:     active → completed   all levels ended and bundle_state not scheduled
         active → stopped     Stop now
bundle:  scheduled → created    claimed in the transaction that inserts the bundle
         scheduled → cancelled  Stop now
         scheduled → denied     permission or policy recheck failed
```

Applying first completes any finished run with the same key in the same transaction, so a slow sweep never blocks re-applying.

## support_log_override

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| run_id | bigint, index | |
| logger | varchar(190) | |
| level | varchar(16) | `debug`, `info`, `warn` |
| starts_at, ends_at | bigint | at most 1,440 minutes apart |
| lifted_at | bigint, null | set by Stop now |

**In force** on a replica when: not lifted, not ended, row still exists, and first seen after that process's first poll. Several rows for one logger resolve to the most detailed.

## support_usage_counter

`name` varchar(190) PK, `value` bigint. Cumulative counts for usage statistics, which must outlive deleted bundles. Names are a fixed set: bundles per scope, bundles per collector, links created, link downloads, recipes applied per publisher source.

## Non-persistent types

- **Collector**: existing fields plus `Scope` and `ScopedFn` ([internal interfaces](contracts/internal-interfaces.md)).
- **Connectivity result, manifest, log entry**: file formats in [bundle-format.md](contracts/bundle-format.md).
- **Recipe**: [recipe.md](contracts/recipe.md).

## Deletion

| Event | Effect |
|---|---|
| Bundle deleted or expired | payload and links removed in the same transaction |
| Org deleted | rows with that `org_id` removed through `orgdelete.Registrar`, children first. Replicas lift overrides at the next poll because the rows are gone. |
| User deleted | nothing removed; a scheduled bundle becomes `denied` when identity lookup fails |
| Cleanup | every 10 min under `serverlock`: expired bundles, expired links of remaining bundles, finished runs older than 7 days |

## Legacy bundles

Entries in the `supportbundle` KV namespace appear as `scope = instance`, `org_id = 0`. With the toggle on they can be listed, viewed, downloaded and deleted by callers with instance access. They cannot be shared, because links need a table row. The adapter can be removed one release after GA.
