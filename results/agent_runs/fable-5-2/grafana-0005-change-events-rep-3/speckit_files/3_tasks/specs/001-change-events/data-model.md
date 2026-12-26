# Data Model: Change Events

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by migrations in `pkg/services/sqlstore/migrations/changeevents_mig.go` and must work on SQLite, MySQL and PostgreSQL. Times are stored as UTC. "enc" marks a column holding a value encrypted with `secrets.Service`; such columns are never selected into API DTOs.

## Entity overview

```text
change_source 1 ──< change_source_host        (allowed repository hosts)
change_source 1 ──< change_source_target      (Also post to)
change_source 1 ──< change_source_link        (linked dashboards / folders)
change_source 1 ──< change_delivery 1 ──< change_event >── 1 annotation (marker, per org)
change_source 1 ──< change_deploy_window >── 1 Alertmanager silence (per org)
```

## change_source

A named connection between CI/CD tools and one organization (FR-001).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40), unique | Generated; the public identifier in the ingest address and in `change_source:` tags. Not a secret. |
| `org_id` | bigint | Owning organization. |
| `name` | varchar(190) | Display name. |
| `name_key` | varchar(255) | Equals `name` while active or disabled; tombstone value when deleted. Unique with `org_id`. |
| `type` | varchar(16) | `github`, `gitlab`, `argocd`, `generic`. Immutable. |
| `formats` | varchar(64) | Subset of the four formats the source accepts. On create: exactly the format matching `type` (FR-011). |
| `default_labels` | text (JSON object) | Validated like delivery labels. |
| `state` | varchar(16) | `active`, `disabled`, `deleted`. |
| `provisioned` | bool | Read-only in UI and API when true (FR-060). |
| `secret_current` | blob enc | Signing secret. |
| `secret_previous` | blob enc, null | Valid until `secret_previous_expires_at`. |
| `secret_previous_expires_at` | datetime, null | |
| `argocd_secret_current` | blob enc, null | Present only when `argocd` is in `formats`. |
| `argocd_secret_previous` | blob enc, null | |
| `argocd_secret_previous_expires_at` | datetime, null | |
| `enrichment_token` | blob enc, null | |
| `enrichment_token_rev` | int | Incremented when the token changes; part of the enrichment cache key. |
| `quiet_enabled` | bool | Default false (FR-043). |
| `quiet_window_seconds` | int | Default 900; 60 to 7200. |
| `quiet_enabled_by` | varchar(40), null | User UID that turned it on for the owning organization. |
| `created_by`, `updated_by` | varchar(40) | User UIDs (or `provisioning`). |
| `created`, `updated` | datetime | |
| `deleted_at` | datetime, null | Start of the Recently deleted period. |

Indexes: unique `(uid)`; unique `(org_id, name_key)`; `(org_id, state)`; `(state, deleted_at)`.

Validation:

- `name`: 1 to 190 characters, unique among non-deleted sources in the organization.
- `formats`: non-empty; enabling `argocd` generates the Argo CD address secret; disabling it clears both Argo CD secrets.
- `quiet_window_seconds` above 7200 is rejected with an explanation (story 4, scenario 7).
- Count of non-deleted sources per organization ≤ `max_sources_per_org` unless 0 (FR-006), checked on create and restore.

State transitions:

```text
            create
              │
              ▼
          ┌────────┐  disable   ┌──────────┐
          │ active │ ─────────▶ │ disabled │
          │        │ ◀───────── │          │
          └────────┘   enable   └──────────┘
              │ delete              │ delete
              ▼                     ▼
          ┌──────────────────────────────┐   restore (returns to the state it had)
          │ deleted (Recently deleted)   │ ───────────────────────────────────────▶ active / disabled
          └──────────────────────────────┘
              │ deleted_retention_days elapsed
              ▼
           purged (row, secrets, hosts, targets, links, windows removed; events kept)
```

Every transition out of `active`, and turning `quiet_enabled` off, deletes the source's pending deliveries and ends its open deploy windows (FR-018, FR-048).

## change_source_host

Repository hosts a source may contact for enrichment (FR-036).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `source_id` | bigint | |
| `host` | varchar(253) | Lower-case DNS name or IP literal. No path, no userinfo. |
| `port` | int, null | Null means the scheme's default port. |
| `provider` | varchar(16) | `github` or `gitlab`. |
| `allow_insecure_http` | bool | Explicit opt-in for plain HTTP. |

Unique `(source_id, host, port)`. Maximum 20 per source. On create, `github.com` (provider `github`) or `gitlab.com` (provider `gitlab`) is added for sources of the matching type.

## change_source_target

Additional organizations a source posts to (FR-049 to FR-054). The owning organization is implicit and has no row.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `source_id` | bigint | |
| `org_id` | bigint | Target organization; must exist and differ from the owner. |
| `added_by` | varchar(40) | User UID that held `changeevents.sources:write` in `org_id` at the time, or `provisioning`. |
| `added_at` | datetime | |
| `deploy_windows` | bool | True only if the user who set it could manage silences in `org_id` at that time (FR-052). |
| `deploy_windows_enabled_by` | varchar(40), null | |

Unique `(source_id, org_id)`; index `(org_id)` for the incoming-sources view. Maximum 50 per source. Rows are removed when the organization is deleted, when a manager removes it, or when an administrator of the target organization stops the source posting there.

## change_source_link

Dashboards and folders on which the Changes annotation is switched on (FR-007).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `source_id` | bigint | |
| `org_id` | bigint | Always the owning organization. |
| `kind` | varchar(16) | `dashboard` or `folder`. |
| `resource_uid` | varchar(40) | |

Unique `(source_id, kind, resource_uid)`; index `(org_id, kind, resource_uid)`. Adding a link requires the acting user to be able to edit that dashboard or folder. A link has no effect on where events are stored or who can read them.

## change_delivery

One accepted delivery (queue entry, replay guard and raw body).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40), unique | The event identifier returned in the acknowledgement. |
| `source_id` | bigint | |
| `org_id` | bigint | Owning organization of the source. |
| `format` | varchar(16) | Recognised format. |
| `dedupe_key` | char(64) | SHA-256 of the format plus the tool's delivery identifier, or of signature and timestamp (Generic), or of the body when the tool sends no identifier. |
| `body` | mediumblob / bytea | Request body only; no headers, no credentials (FR-026). |
| `normalized` | text (JSON) | The mapped event (kind, time, message, deployment id, labels, links, commits). |
| `is_test` | bool | Set by the server for **Send test event** only. |
| `status` | varchar(16) | `pending`, `processed`, `failed`. |
| `attempts` | int | |
| `claimed_by`, `claimed_until` | varchar(64), datetime, null | Worker lease. |
| `received_at` | datetime | |
| `processed_at` | datetime, null | |
| `last_error` | varchar(255), null | Category only. |

Indexes: unique `(source_id, dedupe_key)`; `(status, received_at)`; `(source_id, status)`.

Rules: unmapped event types and refused deliveries create no row. A duplicate insert returns the existing `uid` and changes nothing (FR-017). Pending rows of a source are deleted when it stops being active (FR-018). Rows are removed when no `change_event` refers to them any more.

## change_event

The authoritative, per-organization record of one change (FR-020).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40), unique | Per-organization copy identifier. |
| `org_id` | bigint | Organization this copy was written to. |
| `delivery_id` | bigint | |
| `source_id` | bigint | Kept after the source is purged. |
| `source_uid`, `source_name` | varchar | Denormalised for display after purge. |
| `source_org_id` | bigint | Owning organization of the source; decides who may see the raw delivery. |
| `format` | varchar(16) | |
| `kind` | varchar(32) | `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`. |
| `time` | datetime | Event time. |
| `received_at` | datetime | |
| `message` | text | As received (unescaped). |
| `deployment_id` | varchar(256), null | |
| `service` | varchar(256), null | Copy of the `service` label; null means "applies to every service" (FR-023). |
| `env` | varchar(256), null | Copy of the `env` label. |
| `labels` | text (JSON object) | Default labels overlaid with delivery labels plus internal `change_*` labels. |
| `links` | text (JSON array) | `{title, url}`; `http`/`https` only. |
| `commits` | text (JSON array) | `{repoUrl, sha}` as received. |
| `enrichment` | text (JSON), null | See below. |
| `is_test` | bool | |
| `annotation_id` | bigint, null | Marker annotation in `org_id`. |

Indexes: `(org_id, time)`; `(org_id, service, time)`; `(delivery_id)`; `(source_id, org_id, deployment_id)`.

Field limits (FR-022); a delivery that exceeds any of them is refused with `422`, never truncated:

| Field | Limit |
|---|---|
| Label name | `^[a-zA-Z_][a-zA-Z0-9_]*$`, ≤ 64 characters; names starting with `change_` are ignored on input |
| Label value | 1 to 256 characters, no control characters |
| Labels per event (after merge) | ≤ 32 |
| Message | 1 to 4096 characters |
| Deployment identifier | ≤ 256 printable characters |
| Links | ≤ 10; title ≤ 128; URL ≤ 2048, scheme `http` or `https` |
| Commit references | ≤ 100; first 20 enriched; SHA 7 to 64 hex characters; repository URL ≤ 2048 |
| Event time | Not more than 24 hours in the future |

Label merge: `labels = defaults ∪ delivery`, delivery wins on a shared key (FR-022). Internal labels added by Grafana: `change_kind`, `change_source`, `change_event`, and `change_test=true` for test events.

`enrichment` JSON:

```text
{
  "status": "ok" | "partial" | "failed" | "skipped",
  "commits": [
    {
      "sha": "...",
      "title": "...", "author": "...", "additions": 38, "deletions": 12,
      "pullRequest": { "number": 4412, "title": "..." },
      "failure": null | "host_not_allowed" | "not_authorised" | "not_found" | "rate_limited"
               | "timed_out" | "blocked_address" | "redirected" | "provider_error" | "disabled",
      "providerMessage": "<= 2 KB, served only to readers of the source in its owning organization"
    }
  ]
}
```

## Marker annotation (existing `annotation` table, via `annotations.Repository`)

| Field | Value |
|---|---|
| `org_id` | Target organization |
| dashboard / panel | none (organization annotation) |
| `epoch` | Event time (ms) |
| `text` | HTML-escaped summary line built from the message |
| `tags` | `change`, `change_kind:<kind>`, `change_source:<source uid>`, `change_event:<event uid>`, `change_test:true` (test only), and `<name>:<value>` per label |
| `data` | not used |
| `user_id` | 0 |

The tag `change` and tags with a key starting `change_` are reserved; ordinary annotation writes carrying them are rejected, and marker annotations cannot be updated or deleted through the ordinary annotation API (FR-025).

## change_deploy_window

Link between a source, an organization, a deployment identifier and a silence (FR-044 to FR-048).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `source_id` | bigint | |
| `org_id` | bigint | Organization whose Alertmanager holds the silence. |
| `deployment_id` | varchar(256) | |
| `silence_id` | varchar(64), null | Null when opening failed. |
| `opening_event_uid` | varchar(40) | For the link on the Silences page. |
| `first_opened_at` | datetime | Start of the 8-hour cumulative budget. |
| `ends_at` | datetime | Never later than `first_opened_at + 8h`. |
| `state` | varchar(16) | `open`, `ended`, `expired`, `failed`. |
| `ended_reason` | varchar(32), null | `finished`, `failed`, `source_disabled`, `source_deleted`, `quiet_off`, `target_removed`, `manual`, `window_elapsed`. |
| `last_error` | varchar(255), null | Shown to source managers when the Alertmanager was unavailable. |

Unique `(source_id, org_id, deployment_id)`; index `(state, ends_at)`; index `(org_id, silence_id)`.

State transitions:

```text
deploy.started (service label + deployment id + quiet on [+ target.deploy_windows])
   ├─ no row / row not open, budget left ──▶ create silence ──▶ open
   ├─ row open ──▶ ends_at = min(now + window, first_opened_at + 8h); update silence
   └─ Alertmanager error ──▶ failed (event still recorded)

open ── deploy.finished / deploy.failed, same source + org + deployment id ──▶ ended (silence expired now)
open ── source disabled / deleted, quiet turned off, target removed ─────────▶ ended
open ── silence ended by a user on the Silences page ────────────────────────▶ ended (manual)
open ── ends_at reached ─────────────────────────────────────────────────────▶ expired
```

Test events and duplicate deliveries never touch a window. A finish or failure with no open row does nothing beyond recording the event.

## Derived views (no tables)

- **Incoming source** (FR-053): for organization *B*, the join of `change_source_target(org_id = B)` with `change_source`, exposing only source UID, name, owning organization ID and name, and `deploy_windows`.
- **Enrichment cache**: `remotecache` entries keyed by `changeevents:enrich:<source id>:<token rev>:<host>[:port]:<repo>:<sha>`, TTL 24 hours (FR-041).
- **Rate limit buckets**: in memory, keyed by source ID and, for unknown sources, by client IP.
