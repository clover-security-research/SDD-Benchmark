# Phase 1 Data Model: Change Events

Tables live in the main Grafana database, added in `pkg/services/sqlstore/migrations/change_events_mig.go`. Times are Unix milliseconds in `BIGINT` unless noted. UIDs are `NVARCHAR(40)`. See [research.md](./research.md) for the reasoning.

## change_source

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | Internal |
| `uid` | NVARCHAR(40) | Random. Unique across the instance, because the ingest URL has no org |
| `org_id` | BIGINT | Owning org, immutable |
| `name` | NVARCHAR(190) | 1–190 characters |
| `name_key` | NVARCHAR(255) | Lower-cased name while live, `deleted:<uid>` when deleted. Unique with `org_id` |
| `type` | NVARCHAR(16) | `github`, `gitlab`, `argocd`, `generic`. Immutable |
| `formats` | TEXT | JSON list of accepted formats. Always contains `type` |
| `default_labels` | TEXT | JSON map, validated like event labels |
| `quiet_enabled` | BOOL | Default false |
| `quiet_window_seconds` | INT | Default 900. 60–7200 |
| `state` | NVARCHAR(16) | `active`, `disabled`, `deleted` |
| `state_before_delete` | NVARCHAR(16) NULL | Restored by restore |
| `deleted_at` | BIGINT NULL | Start of the retention period |
| `secure_json_data` | TEXT | Encrypted map, see below |
| `signing_prev_expires_at` | BIGINT NULL | Validity of the previous signing secret |
| `argocd_prev_expires_at` | BIGINT NULL | Validity of the previous Argo CD key |
| `provisioned` | BOOL | Read-only in API and UI when true |
| `provisioned_from` | NVARCHAR(255) NULL | File identity, used to remove sources dropped from files |
| `version` | BIGINT | Optimistic lock |
| `created`, `updated` | DATETIME | `updated` is required by the secrets migrator |
| `created_by`, `updated_by` | NVARCHAR(190) | Display only, never used for authorization |

Indexes: unique `uid`; unique `(org_id, name_key)`; `(state, deleted_at)`.

**`secure_json_data` keys**: `signingSecret`, `signingSecretPrevious`, `argocdKey`, `argocdKeyPrevious`, `connectionToken.<connectionUid>`.

**State transitions**

| From | Action | To | Side effects in the same transaction |
|---|---|---|---|
| active | disable | disabled | Request end of open windows |
| disabled | enable | active | None. Closed windows stay closed |
| active, disabled | delete | deleted | Record previous state, release name, request end of open windows, open a gap |
| deleted | restore | previous state | Re-check name and org limit, close the gap. Previous-credential expiry is unchanged |
| deleted | purge after retention | removed | Delete source, credentials, connections, cache, links, targets, gaps, windows and raw deliveries |

A name collision on restore returns `409`; the caller retries with a new name.

## change_source_connection

| Column | Type | Notes |
|---|---|---|
| `id`, `uid` | | `uid` keys the token |
| `source_id` | BIGINT | |
| `provider` | NVARCHAR(16) | `github` or `gitlab` |
| `scheme` | NVARCHAR(8) | `https` or `http` |
| `host` | NVARCHAR(255) | Lower-case ASCII (punycode), no user info, path or port |
| `port` | INT | Explicit; defaults to 443 or 80 |
| `allow_insecure_token` | BOOL | Must be true to store a token on `http` |
| `generation` | BIGINT | Incremented when the address or token changes |

Unique `(source_id, scheme, host, port)`.

Rules:
- Changing `scheme`, `host` or `port` on a connection that has a token returns `400` unless the request supplies a new token or `clearToken: true`.
- Matching an event uses exact scheme, host and port. An event URL without a port uses the scheme's default.

## change_source_target

| Column | Type | Notes |
|---|---|---|
| `source_id`, `org_id` | BIGINT | Unique together |
| `active` | BOOL | False after the owner removes the target |
| `authorized_by`, `authorized_at` | | Who added it; informational |
| `blocked` | BOOL | Set by the target org |
| `blocked_by`, `blocked_at` | | |

Removing a target keeps the row, so a block survives removal and re-adding. An org receives events only if `active AND NOT blocked` and the org exists. The owning org has no row and cannot be a target.

## change_source_link

`source_id`, `kind` (`dashboard` or `folder`), `resource_uid`. Unique on all three. Refers to the owning org only. A missing dashboard or folder is ignored when resolving.

## change_source_gap

`source_id`, `started_at`, `ended_at NULL`. One row per deletion. Shown on the source page as the period when deliveries were refused.

## change_source_service

`source_id`, `org_id`, `service` (NVARCHAR 100), `last_seen_at`, `is_default` (BOOL). Unique on the first three. Updated when a non-test event with a `service` label is written.

**Coverage (FR-024)**: a source covers service S in an org if S is the `service` default label, or a row exists with `last_seen_at` in the last 30 days. For this lookup the default label is stored as a row with `is_default` set, which does not expire while the label is configured.

## change_delivery

Owned by the owning org. Never returned by annotation or event endpoints.

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `source_id`, `org_id` | BIGINT | |
| `event_uid` | NVARCHAR(40) | Returned in the `202`; shared by the event in every org |
| `dedupe_key` | CHAR(64) | Unique with `source_id` |
| `format` | NVARCHAR(16) | |
| `event_type` | NVARCHAR(64) | From an allow-list, never raw header text |
| `is_test` | BOOL | Set only by the server |
| `state` | NVARCHAR(16) | `pending`, `done`, `ignored`, `refused`, `failed` |
| `normalized` | MEDIUMTEXT NULL | Normalised event; cleared with the body |
| `body` | MEDIUMBLOB NULL | Exact bytes, at most 1 MiB |
| `diagnostics` | TEXT NULL | JSON list of code, message and optional provider status/text |
| `enrichment_state` | NVARCHAR(16) | `none`, `pending`, `done`, `unavailable` |
| `received_at`, `body_removed_at` | BIGINT | |

Indexes: unique `(source_id, dedupe_key)`; `(source_id, received_at)`; unique `event_uid`; `received_at`.

Unsupported event types are stored as `ignored` with no body, no normalised event and no tasks.

**Diagnostic codes**: `labels_dropped`, `reserved_labels_dropped`, `tags_truncated`, `no_service_label`, `no_deployment_id`, `alerting_disabled`, `silence_rejected`, `silence_limit`, `late_start`, `ended_manually`, `window_ceiling`, `connection_not_approved`, `invalid_commit_reference`, `address_denied`, `provider_error`, `target_write_failed`, `source_inactive`.

## change_delivery_task

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `delivery_id` | BIGINT | |
| `kind` | NVARCHAR(16) | `write` or `enrich` |
| `org_id` | BIGINT | Destination; owning org for `enrich` |
| `state` | NVARCHAR(16) | `pending`, `done`, `skipped`, `failed` |
| `attempts`, `next_attempt_at` | | Backoff |
| `lease_owner`, `lease_until` | | 60 s lease |

Unique `(delivery_id, kind, org_id)`. Index `(state, next_attempt_at)`.

`write` → `done` when the event exists in the org, `skipped` when the re-check refuses it, `failed` after 24 h.

## change_event

One row per delivery per org. Survives purging the source, so names are copied.

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `uid`, `org_id` | | Unique together |
| `annotation_id` | BIGINT | 0 while a remote write is in progress |
| `source_uid`, `source_name` | | Name at the time of the event |
| `owner_org_id` | BIGINT | For the owning org's name in target orgs |
| `kind` | NVARCHAR(32) | |
| `service`, `environment` | NVARCHAR(100) | Empty if absent. Environment is label `env`, else `environment` |
| `epoch` | BIGINT | Event time |
| `received_at` | BIGINT | |
| `is_test` | BOOL | |
| `search_text` | TEXT | Lower-cased message, labels, commit and PR titles, for the text filter |
| `written_text` | TEXT | Last annotation text written by the system |

Indexes: unique `(org_id, uid)`; `(org_id, annotation_id)`; `(org_id, epoch)`; `(org_id, service, epoch)`; `(source_uid, org_id)`.

The cleanup job deletes rows whose annotation no longer exists.

## change_deploy_window

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `source_id`, `org_id` | BIGINT | |
| `deployment_key` | CHAR(64) | SHA-256 of the deployment ID |
| `deployment_id` | NVARCHAR(255) | For display |
| `event_uid` | NVARCHAR(40) | Event that opened it; used in the comment link |
| `matchers` | TEXT | Labels at opening. Fixed for the life of the window |
| `state` | NVARCHAR(24) | See below |
| `first_opened_at`, `ends_at` | BIGINT | `ends_at` ≤ `first_opened_at` + 6 h |
| `last_finish_event_time` | BIGINT NULL | Detects late starts |
| `silence_id` | NVARCHAR(64) NULL | |
| `applied_ends_at` | BIGINT NULL | What Alertmanager was last told |
| `reconcile_at`, `lease_owner`, `lease_until` | | Reconciler scheduling |

Unique `(source_id, org_id, deployment_key)`.

| State | Meaning | On a new start for the same deployment |
|---|---|---|
| *(no row)* | Never seen | Open |
| `open` | Silence wanted until `ends_at` | Extend to `min(now + window, first_opened_at + 6h)` |
| `lapsed` | Window ran out | Reopen under the original 6 h ceiling, otherwise diagnostic `window_ceiling` |
| `ended_manually` | A user ended the silence | Do nothing until a finish |
| `revoked` | Source or target was stopped | As `lapsed` |
| `finished` | Finish or failure seen | If event time is later than `last_finish_event_time`, open a new window. Otherwise diagnostic `late_start` |

A finish moves any state to `finished` and requests immediate end of the silence. A finish with no row inserts one as `finished`. Events with `is_test` never touch this table.

If a start is processed more than one window length after it was received, no silence is opened.

## change_commit_cache

`source_id`, `connection_uid`, `generation`, `repo`, `sha`, `payload` (TEXT), `fetched_at`. Unique on the first five. Entries older than 24 h are ignored and later deleted. Failures are not cached.

## Annotation written for each event

| Field | Value |
|---|---|
| `org_id` | Destination org |
| `dashboard_id`, `dashboard_uid`, `panel_id`, `user_id` | Empty or 0 (organization annotation) |
| `epoch`, `epoch_end` | Event time |
| `text` | HTML-escaped one-line summary |
| `tags` | `change`, `change_kind:<kind>`, `change_source:<sourceUid>`, `service:<v>`, `env:<v>`, and `change_test` for tests |
| `data` | Readable event, `ChangeEventData` in the [read contract](./contracts/read-api.md) |

Tags must fit the byte limit in `[annotations] tags_length` (500 by default). If multi-byte values exceed it, `env` and then `service` are omitted with diagnostic `tags_truncated`; filtering is unaffected because it uses `change_event`.

`data` never contains the raw delivery, ingest URL, credentials or provider errors.

## Event validation

| Item | Rule |
|---|---|
| Label key, value | 1–100 characters, no control characters. Longer entries are dropped and noted |
| Labels per event | 32 after merging. `service`, `env` and `environment` are kept first, then alphabetical order |
| Reserved | Keys starting with `change_` are dropped from defaults and deliveries |
| Merge | Defaults overlaid with non-empty delivery labels |
| Message | 2,000 characters, truncated |
| Links | 10 at most; absolute `http`/`https`, no user info, 2,048 characters; others dropped |
| Commits | First 20 kept, `moreCommits` set when there are more |
| Repository URL | Absolute `http`/`https`, no user info; path segments match `[A-Za-z0-9_.-]+` and are not `.` or `..` |
| Commit SHA | 40 or 64 hexadecimal characters |
| Deployment ID | 1–255 characters, otherwise treated as missing |
| Event time | Within 30 days before and 5 minutes after receipt; otherwise the received time is used |

If dropping labels would lose one that narrows a silence, the resulting silence would be wider than the event. Quiet mode is therefore skipped for any event whose labels were dropped for length or count, with diagnostic `labels_dropped`.
