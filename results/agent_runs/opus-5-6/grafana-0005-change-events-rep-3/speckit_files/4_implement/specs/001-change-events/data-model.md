# Data Model: Change Events

New tables in the Grafana SQL database (SQLite, MySQL, PostgreSQL), created in `pkg/services/sqlstore/migrations/change_events_mig.go`. There are no foreign keys, following `contribute/backend/style-guide.md`. Times are Unix milliseconds (`BIGINT`). JSON is stored as text. Reasons for the design are in [research.md](research.md).

```text
change_source 1──* change_source_credential
              1──* change_source_provider
              1──* change_source_target ──> org
              1──* change_delivery 1──* change_event (one per org) 1──1 annotation
              1──* change_deployment 1──* change_window (one per org) ──> silence
              1──* change_enrichment (24 h cache)
```

## change_source

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `uid` | nvarchar(40) | Unique across the instance, because the ingest URL has no org |
| `org_id` | bigint | Owning org |
| `name` | nvarchar(190) | |
| `type` | nvarchar(20) | `github`, `gitlab`, `argocd`, `generic` |
| `default_labels` | text | JSON object |
| `linked_dashboards`, `linked_folders` | text | JSON arrays of UIDs in the owning org |
| `argocd_enabled` | bool | True on creation for type `argocd`, otherwise false |
| `quiet_enabled` | bool | Default false |
| `quiet_window_seconds` | int | Default 900, range 60–7200 |
| `state` | nvarchar(10) | `active`, `disabled`, `deleted` |
| `state_before_delete` | nvarchar(10), null | Used by restore |
| `deleted_at`, `deleted_by` | bigint, null | |
| `delete_marker` | bigint | 0 while live; the row's `id` once deleted |
| `last_gap_from`, `last_gap_to` | bigint, null | Last period when deliveries were refused because of deletion |
| `generation` | bigint | +1 on disable, enable, delete and restore |
| `write_seq` | bigint | +1 in each writing transaction; takes the row lock |
| `version` | bigint | Optimistic lock for API updates |
| `provisioned_from` | nvarchar(255), null | File name; makes the source read-only in the UI and API |
| `created`, `created_by`, `updated`, `updated_by` | bigint | |

**Indexes**: unique `(uid)`; unique `(org_id, name, delete_marker)`; `(state, deleted_at)`.

`delete_marker` lets a new source reuse the name of a deleted one. Restoring then fails with `409` unless a new name is given.

**Validation**

- `name` is required, at most 190 characters, with no control characters.
- `uid` is 1–40 characters from `[a-zA-Z0-9_-]`. `incoming` and `target-orgs` are reserved for routes.
- Labels follow [Labels](#labels).
- The number of sources in the org that are not deleted must be below the limit on create and restore (FR-008).

**State transitions**

| From | Action | To | Effects in the same transaction |
| --- | --- | --- | --- |
| – | create | `active` | Signing secret generated |
| `active` | disable | `disabled` | `generation`+1; pending deliveries `discarded`; open windows `closing` |
| `disabled` | enable | `active` | `generation`+1 |
| `active`, `disabled` | delete | `deleted` | As disable; `state_before_delete` and `delete_marker` set |
| `deleted` (within retention) | restore | `state_before_delete` | `generation`+1; gap recorded |
| `deleted` (after retention) | purge | row removed | Credentials, providers, links, raw deliveries, cache and finished windows removed; events stay |

## change_source_credential

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `source_id` | bigint | |
| `kind` | nvarchar(10) | `signing`, `argocd` |
| `encrypted_value` | text | Base64 of `secrets.Service` output |
| `is_current` | bool | |
| `expires_at` | bigint, null | Null for the current one; rotation time + 24 h for superseded ones |
| `created`, `created_by` | bigint | |

**Index**: `(source_id, kind)`.

- Generated values are 32 random bytes, encoded as text. Supplied values must have at least 16 characters (signing) or 32 characters (Argo CD).
- A credential is valid when `is_current` is true or `expires_at` is in the future. Revoking deletes the row.
- Disabling Argo CD deliveries deletes all `argocd` rows. Enabling them again creates a new credential.

## change_source_provider

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `source_id` | bigint | |
| `uid` | nvarchar(40) | Lets an update keep a stored token without sending it |
| `kind` | nvarchar(10) | `github`, `gitlab` |
| `scheme`, `host`, `port` | nvarchar(5), nvarchar(253), int | Lower-case host; explicit port |
| `encrypted_token` | text, null | |

**Index**: unique `(source_id, scheme, host, port)`.

- `github.com` and `gitlab.com` are available without a row. A row is needed only to add a token.
- Changing the scheme, host or port clears the token, so a stored token can never be sent to a new address.
- Paths, user information, queries and fragments in the address are refused.

## change_source_target

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `source_id`, `org_id` | bigint | `org_id` differs from the owning org |
| `state` | nvarchar(10) | `active`, `removed` (stopped by the receiving org) |
| `added_by`, `created`, `updated` | bigint | |

**Indexes**: unique `(source_id, org_id)`; `(org_id, state)`.

A `removed` row is kept so that restoring the source or saving an old form does not bring the link back. Only a permitted re-add makes it `active`.

## change_delivery

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `source_id`, `source_generation` | bigint | Generation when accepted |
| `event_uid` | nvarchar(40) | Returned in the `202` response |
| `dedupe_key` | nvarchar(100) | See research R10 |
| `format` | nvarchar(10) | |
| `event_type` | nvarchar(64) | From the tool's event header, if any |
| `body` | longblob | Exactly as received |
| `normalized` | mediumtext | Parsed event, JSON |
| `received_at`, `last_received_at` | bigint | |
| `repeat_count` | int | |
| `state` | nvarchar(10) | `pending`, `done`, `discarded`, `failed` |
| `enrich_state` | nvarchar(10) | `none`, `pending`, `done`, `failed` |
| `attempts`, `next_attempt_at`, `lease_until`, `lease_owner` | int, bigint, bigint, nvarchar(64) | Work claims, used by both stages |
| `provider_excerpts` | text, null | At most 2 KB per provider reply |

**Indexes**: unique `(source_id, dedupe_key)`; unique `(event_uid)`; `(state, next_attempt_at)`; `(enrich_state, next_attempt_at)`; `(source_id, received_at)`.

- Never stores credentials or signature headers.
- Rows are deleted 30 days after `received_at`.

## change_event

One row per event **and org**.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `org_id` | bigint | Org the event is shown in |
| `uid` | nvarchar(40) | Same value in every org |
| `annotation_id` | bigint | |
| `source_org_id` | bigint | Owning org |
| `source_uid`, `source_name` | nvarchar(40), nvarchar(190) | Copied, so events outlive the source |
| `kind` | nvarchar(20) | See below |
| `is_test` | bool | |
| `event_time` | bigint | Original time |
| `time_reported` | bool | False if the received time was used |
| `received_at` | bigint | |
| `labels` | text | JSON object, complete and unmodified |
| `service`, `env` | nvarchar(200) | Copied from labels for filtering; empty if absent |
| `deployment_id` | nvarchar(200) | As shown to users |
| `deployment_key` | nvarchar(64) | Research R11 |
| `repository_url` | nvarchar(2048) | |
| `links` | text | JSON `[{title, url}]`, `http` and `https` only, at most 10 |
| `commits` | mediumtext | JSON, at most 20: `{sha, title, author, url, additions, deletions, change: {number, title, url}, status, reason, httpStatus}` |
| `quiet_status` | nvarchar(20) | `not_applicable`, `pending`, `opened`, `extended`, `ended`, `skipped`, `failed` |
| `quiet_reason` | nvarchar(40) | Code from the list below |

**Indexes**: unique `(org_id, uid)`; unique `(annotation_id)`; `(org_id, service, event_time)`; `(source_org_id, source_uid, event_time)`.

**Kinds**: `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`.

**Quiet reasons**: `setting_off`, `test_event`, `no_service_label`, `already_finished`, `limit_reached`, `removed_by_user`, `duplicate_delivery`, `processing_delayed`, `alerting_unavailable`, `silence_error`.

**Rules**

- An event uses the reported time unless it is missing or more than 5 minutes in the future.
- The message is plain text, at most 1,000 characters. It is stored HTML-escaped in `annotation.text`.
- Rows whose annotation no longer exists are hidden by the join and removed by cleanup.
- **Order matters**: never delete a `change_event` row while its annotation exists. The public dashboard exclusion depends on the row.

## change_deployment

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `source_id` | bigint | |
| `deployment_key` | nvarchar(64) | |
| `cycle_started_at` | bigint, null | Received time of the first start since the last finish or failure |
| `last_terminal_at` | bigint, null | Time of the latest finish or failure |

**Index**: unique `(source_id, deployment_key)`.

Finished deployments are removed after 30 days without activity. Unfinished ones are kept until the source is purged, because they hold the six-hour limit.

## change_window

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `uid` | nvarchar(40) | Identifies the silence's creator (`change-window:<uid>`) |
| `source_id`, `org_id` | bigint | |
| `deployment_key` | nvarchar(64) | `event:<event uid>` when the start has no deployment ID |
| `event_uid` | nvarchar(40) | Start event that opened it |
| `matchers` | text | JSON labels |
| `starts_at`, `ends_at`, `limit_at` | bigint | `limit_at` = `cycle_started_at` + 6 h |
| `state` | nvarchar(10) | `opening`, `open`, `closing`, `closed`, `removed`, `failed` |
| `silence_id` | nvarchar(40), null | |
| `revision` | bigint | Changes with every desired-state change |
| `next_attempt_at`, `lease_until` | bigint | |

**Indexes**: unique `(source_id, org_id, deployment_key)`; `(state, next_attempt_at)`.

**State transitions**

| Event | From | To |
| --- | --- | --- |
| Start allowed | none, `closed`, `failed` | `opening` |
| Silence created, `revision` unchanged | `opening` | `open` |
| Another start | `opening`, `open` | same state; `ends_at = min(received + window, limit_at)`, never earlier than before |
| Silence found expired early | `open` | `removed` |
| Finish or failure; source stopped; quiet turned off; org removed | `opening`, `open` | `closing` |
| Silence deleted, or `ends_at` passed | `closing`, `open` | `closed` |
| Alerting unavailable until `ends_at` | `opening` | `failed` |
| Finish or failure | `removed`, `failed` | `closed` |

**A start opens a window only if all of these hold**

1. Quiet during deploys is on, and the event is not a test or a duplicate.
2. The event has a non-empty `service` label.
3. The start is newer than `last_terminal_at` (research R11).
4. `received + window` has not passed, and `limit_at` has not been reached.
5. There is no `removed` window for this cycle.

Condition 5 and the limit are cleared by a finish or failure.

## change_enrichment

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint, PK | |
| `source_id` | bigint | Never shared between sources |
| `cache_key` | nvarchar(64) | Hash of provider entry, repository and commit |
| `result` | text | Same shape as an entry in `change_event.commits` |
| `fetched_at` | bigint | Successful results are reused for 24 h |

**Indexes**: unique `(source_id, cache_key)`; `(fetched_at)`.

## Labels

- Final labels are the source defaults overlaid by the delivery's. Empty values are treated as absent before merging, so an empty delivery value leaves the default in place.
- Limits and name syntax: research R8.
- `change_*` labels are removed from deliveries and refused in source settings.

## Services covered by a source

An event without `service` matches service *X* in an org when either is true:

- the same source has an event with `service = X` in that org in the last 30 days;
- the request names a dashboard that is linked to the source, directly or through a folder, and the org is the source's owning org.

## Changes to existing data

| Where | Change |
| --- | --- |
| `annotation`, `annotation_tag`, `tag` | No schema change |
| `annotations.ItemQuery` | New `ExcludeChangeEvents bool`, default false |
| Org deletion | Through the existing `RegisterDelete` hook (`pkg/services/org/orgdelete`), deleting an org also deletes its rows in `change_source`, `change_event`, `change_source_target` and `change_window` |
| `pkg/services/secrets/migrator` | Rotators for `change_source_credential.encrypted_value` and `change_source_provider.encrypted_token` |

The reconciler treats a window whose source no longer exists as `closing`, so silences opened in other orgs end. Cleanup removes the remaining child rows.

## Retention

One job, run every 10 minutes under `serverlock`, deletes in batches:

| Data | Removed |
| --- | --- |
| Raw deliveries and provider excerpts | After 30 days |
| Deleted sources with their credentials and deliveries | After `deleted_source_retention` (30 days) |
| Expired credentials | After expiry |
| `change_event` rows without an annotation | At the next run |
| Links to deleted orgs | At the next run, or when an event is written |
| Finished deployments and windows | After 30 days without activity |
| Enrichment cache | After 24 hours |
