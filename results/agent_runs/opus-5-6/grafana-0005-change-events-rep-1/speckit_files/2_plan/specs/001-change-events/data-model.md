# Data Model: Change Events

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are new. Migrations go in `pkg/services/sqlstore/migrations/change_events_mig.go` and run whether or not the toggle is on. Times are Unix milliseconds. Hash columns hold SHA-256 hex, which avoids MySQL's case-insensitive matching and index-length limits.

## Relationships

```text
change_source 1─* change_source_secret      signing and Argo CD credentials
              1─* change_source_host        approved provider hosts and tokens
              1─* change_source_org         receiving orgs
              1─* change_commit_cache
              1─* change_delivery 1─* change_delivery_task
                       │ event_uid
                       ├─* change_event (one per org) 1─1 annotation
                       └─1 change_enrichment
change_source 1─* change_deploy_window (one per org and deployment)
```

## change_source

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40), unique | Used in the ingest URL. Not a secret |
| `org_id` | bigint | Owning org |
| `name` | varchar(190) | |
| `type` | varchar(20) | `github`, `gitlab`, `argocd`, `generic` |
| `enabled` | bool | |
| `emergency_off` | bool | Turned off by a user although provisioned |
| `default_labels` | text (JSON) | |
| `linked_dashboards`, `linked_folders` | text (JSON) | UIDs in the owning org |
| `argocd_enabled` | bool | Defaults to true only for type `argocd` |
| `enrichment_enabled` | bool | |
| `quiet_enabled` | bool | Defaults to false |
| `quiet_window_seconds` | int | Default 900 |
| `generation` | bigint | Increases on disable, enable, delete and restore |
| `version` | bigint | Optimistic concurrency for edits |
| `provisioned_from` | varchar(255) | File name. Empty if not provisioned |
| `provisioned_orgs` | text (JSON) | Org list last applied from file |
| `deleted_at` | bigint | 0 when not deleted |
| `delete_reason` | varchar(20) | Empty or `leaked` |
| `created`, `updated`, `created_by`, `updated_by` | | Audit information only; never used for authorisation |

**Unique**: `(org_id, name, deleted_at)`, which enforces unique names among non-deleted sources on all databases.

**Validation**

- Name: 1–190 characters. At most `max_sources_per_org` non-deleted sources per org, checked in the insert transaction.
- Default labels follow the label rules below, but errors are returned instead of labels being dropped.
- `quiet_window_seconds`: 60–7200.

**States**

```text
active ⇄ disabled
active | disabled → deleted → (restored to its earlier enabled state) | purged after retention
```

Leaving `active` increases `generation` and closes all the source's windows in the same transaction.

## change_source_secret

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `source_uid` | varchar(40) | |
| `kind` | varchar(20) | `signing` or `argocd` |
| `slot` | varchar(10) | `current` or `previous` |
| `value` | blob | Encrypted |
| `expires_at` | bigint | Set for `previous` only |
| `created` | bigint | |

**Unique**: `(source_uid, kind, slot)`, so at most one previous credential exists.

Generated values are 32 random bytes from `crypto/rand`. Provisioned values need at least 32 characters. Rotation moves `current` to `previous` with a 24-hour expiry and overwrites any older previous value. Immediate revocation deletes `previous`.

## change_source_host

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `source_uid` | varchar(40) | |
| `provider` | varchar(20) | `github` or `gitlab` |
| `scheme`, `host`, `port` | | Host in lower case. Together these form the destination |
| `token` | blob, nullable | Encrypted |

**Unique**: `(source_uid, scheme, host, port)`. Changing a destination clears its token. `http` requires an explicit `allowInsecure` in the request. `github.com` and `gitlab.com` are implied; rows for them exist only to hold a token.

## change_source_org

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `source_uid`, `org_id` | | Unique together |
| `state` | varchar(20) | `active`, or `removed_by_org` |
| `added_by`, `updated` | | |

The owning org is implicit and has no row. When the owning org removes an entry, its row is deleted. When the receiving org removes itself, the row becomes `removed_by_org`; only someone with `changesources:write` in that org, or a changed file entry (R17), can make it active again.

## change_delivery

One authenticated, supported delivery.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `event_uid` | varchar(40), indexed | Event this delivery created or was merged into |
| `source_uid`, `generation` | | Source state at acceptance |
| `format` | varchar(20) | |
| `dedupe_hash` | char(64) | |
| `normalized` | mediumtext (JSON) | Input for publishing. Cleared when all tasks finish |
| `body` | mediumblob, nullable | Gzipped JSON body. **Restricted** |
| `enrich_status` | int, nullable | Provider status. **Restricted** |
| `enrich_detail` | text, nullable | First 2 KB of the provider response. **Restricted** |
| `is_test` | bool | Set only by the internal test call |
| `received_at` | bigint | |

**Unique**: `(source_uid, dedupe_hash)`.

Restricted columns are read by one store method, used only by the restricted endpoint. Headers and URLs are never stored. The body is removed once the owning org's event no longer exists.

## change_delivery_task

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `delivery_id`, `org_id`, `kind` | | Unique together. Kinds: `publish`, `enrich` (org 0), `annotate` |
| `status` | varchar(20) | `pending`, `done`, `discarded`, `failed` |
| `attempts`, `next_run_at` | | Exponential backoff. `failed` after 10 attempts |
| `lease_owner`, `lease_until` | | |

**Index**: `(status, next_run_at)`.

- `publish` writes the event in one org.
- `enrich` fetches commit context once per event, then queues `annotate` for each org.
- `annotate` updates the annotation text unless a user has edited it, and waits until the event is published.

## change_event

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `event_uid`, `org_id` | | Unique as `(org_id, event_uid)`. The UID is the same in every org |
| `annotation_id` | bigint, unique | |
| `annotation_updated` | bigint | Last update by Grafana. Differs from the annotation once a user edits it |
| `source_uid`, `source_name`, `source_org_id` | | Name is copied so history survives a purge |
| `event_key_hash` | char(64), nullable | Unique with `(org_id, source_uid)`. Merges repeats |
| `kind` | varchar(30) | See FR-020 |
| `time`, `received_at` | bigint | |
| `message` | varchar(1000) | |
| `author` | varchar(255) | |
| `deployment_id` | varchar(255) | |
| `labels` | text (JSON) | Full label set |
| `labels_dropped` | int | Labels dropped or shortened |
| `service_hash`, `env_hash` | char(64) | Empty when not set. Used for exact filtering |
| `repository`, `commits`, `links` | text (JSON) | |
| `quiet_status` | varchar(30) | See below |
| `search_text` | text | Lower-case message, author, repository, SHAs and labels |
| `is_test` | bool | |

**Indexes**: `(org_id, time, id)`, `(org_id, service_hash, time)`, `(source_uid)`.

`quiet_status` is one of `not_applicable`, `off`, `opened`, `extended`, `closed`, `no_service`, `too_old`, `out_of_order`, `labels_incomplete`, `expired_by_user`, `limit_reached` or `failed`. All readers see the category. Failure detail is restricted to source managers in the owning org.

### Label and content rules

| Item | Limit | When exceeded |
|---|---|---|
| Labels | 32 per event | Extra labels dropped, keeping `service` and `env` |
| Label name | `[a-zA-Z_][a-zA-Z0-9_]*`, 100 characters | Label dropped |
| Label value | 200 characters | Shortened |
| Reserved name (`change_*`, `__*`) | | Ignored; not counted as dropped |
| Empty value | | Treated as not set |
| Message | 1000 characters | Shortened |
| Links | 10, `http` or `https`, 2048 characters | Others dropped |
| Commits | 20 | Extra commits not kept |
| Deployment ID | 255 characters | Generic: refused. Others: replaced by its hash |

If `labels_dropped` is above 0, no window opens (`labels_incomplete`).

## change_enrichment

| Column | Type | Notes |
|---|---|---|
| `event_uid` | varchar(40) PK | |
| `status` | varchar(20) | `pending`, `ok`, `partial`, `skipped`, `failed` |
| `failure_category` | varchar(30) | `not_found`, `access_denied`, `rate_limited`, `timeout`, `blocked`, `provider_error` |
| `commits` | text (JSON) | SHA, title, author, additions, deletions, PR number, title and URL |
| `search_text` | text | |

Kept apart from `change_event` so that enrichment finishing before an org is published cannot be lost.

## change_deploy_window

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id`, `source_uid`, `deployment_hash` | | Unique together. Without a deployment ID, the hash is of the event UID |
| `deployment_id`, `event_uid`, `labels` | | From the event that opened the window |
| `desired` | varchar(10) | `open` or `closed` |
| `status` | varchar(20) | `pending`, `active`, `closed`, `suppressed`, `failed` |
| `close_reason` | varchar(30) | `finished`, `elapsed`, `source_inactive`, `quiet_off`, `org_removed`, `limit_reached` |
| `opened_at`, `ends_at` | bigint | Current quiet period |
| `quiet_ms` | bigint | Earlier quiet time since the last finish |
| `last_finish_time` | bigint | Event time of the last finish or failure |
| `silence_id`, `silence_starts_at`, `silence_ends_at` | | Applied state |
| `version`, `lease_until`, `next_run_at`, `last_error` | | Reconciler |

**Transitions**

| Trigger | Condition | Result |
|---|---|---|
| Start | Quieting off, test event, no service, too old, incomplete labels, or time ≤ `last_finish_time` | No change to the window; reason stored on the event |
| Start | `suppressed` | No change |
| Start | Accumulated quiet time has reached the maximum | No change (`limit_reached`) |
| Start | Otherwise | `desired=open`; `ends_at = min(now + window, now + remaining allowance)` |
| Finish or failure | | `desired=closed`; `quiet_ms=0`; `last_finish_time` set. Creates the row if none exists |
| `ends_at` passes | | `closed` (`elapsed`); quiet time added to `quiet_ms` |
| Silence expired early by a user | | `suppressed`, permanently for this deployment |
| Source disabled or deleted, quieting off, org removed | | `desired=closed` |
| Silence cannot be created | | Retried until `ends_at`, then `failed` |

## change_commit_cache

`(source_uid, host, repository, sha)` unique, with `result` (JSON) and `expires_at`. Stores successful lookups for 24 hours.

## Changes to existing code

| Where | Change |
|---|---|
| `annotations.ItemQuery` | `OnlyChangeEvents` and `ExcludeChangeEvents`, not exposed over HTTP |
| `secrets/migrator` | Re-encrypt `change_source_secret.value` and `change_source_host.token` |
| `orgdelete.Registrar` | Remove an org's rows. Windows in other orgs from its sources are closed first |

## Cleanup

Every 10 minutes, on one instance (`serverlock.LockAndExecute`):

- Purge sources past `deleted_source_retention`, with their secrets, hosts, org rows and cache.
- Delete `change_event` rows whose annotation is gone, then unused enrichment and raw bodies.
- Delete expired previous credentials and cache entries.
- Delete finished tasks after 7 days. Delete closed windows, and deliveries whose event is gone, after 30 days.
