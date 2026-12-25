# Data Model: Change Events

**Feature**: `001-change-events` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This maps the spec's Key Entities to storage. Table and column names are proposals for the migration in `pkg/services/sqlstore/migrations/`. Types follow the repository's xorm conventions.

## Entity mapping

| Spec entity | Storage |
| --- | --- |
| Change Source | `change_source` plus `change_source_target_org` |
| Change Event | An organization-level annotation (`annotation` table, via `annotations.Repository`) plus `change_event_detail` |
| Deploy Window | `change_deploy_window` |
| Delivery | Not a separate record. Kept as the raw body in `change_event_detail.raw_body` |
| Enrichment Result | Stored on `change_event_detail.enrichment` (JSON). Cached in memory for 24 h (research R11) |

## Table: `change_source`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint PK autoincrement | Internal key |
| `uid` | varchar(40) unique | Ingest identifier. 128 bits of randomness (R6). Not guessable |
| `org_id` | bigint, indexed | Owning organization (FR-007) |
| `name` | varchar(190) | Unique per org among non-deleted sources |
| `type` | varchar(16) | `github`, `gitlab`, `argocd`, `generic` |
| `default_labels` | text (JSON object) | Overlaid by delivery labels, delivery wins (FR-023) |
| `linked_dashboards` | text (JSON array of UIDs) | Controls where the Changes annotation is switched on, nothing else (spec Assumptions) |
| `linked_folders` | text (JSON array of UIDs) | As above |
| `signing_secret` | text | Encrypted via encryption service (R5). Not returned in reads (FR-006) |
| `previous_secret` | text, nullable | Encrypted. Present only within 24 h of rotation (FR-004) |
| `previous_secret_expires_at` | bigint, nullable | Unix ms. Previous secret ignored after this (US8) |
| `enrichment_token` | text, nullable | Encrypted. Never returned after set (FR-006) |
| `trusted_enrichment_hosts` | text (JSON array) | Hosts that may receive the token and API calls (FR-037) |
| `quiet_enabled` | boolean, default false | Off by default (FR-045) |
| `window_seconds` | int, default 900 | Capped at 7200 (FR-050) |
| `state` | varchar(16) | `active`, `disabled`, `deleted` |
| `deleted_at` | bigint, nullable | Unix ms. Purged after retention (FR-019) |
| `created_by` | bigint | Recorded for audit only; does not gate access (FR-007) |
| `created`, `updated` | bigint | Unix ms |

Indexes: unique (`uid`); unique (`org_id`, `name`); index (`org_id`, `state`).

Validation:
- `name`: required, 1 to 190 characters.
- `type`: must be one of the four values.
- `window_seconds`: between 60 and 7200. Values above 7200 are capped with a warning in the response, not rejected (FR-050, spec edge case).
- `trusted_enrichment_hosts`: each entry must be a host or `host:port`, with no path. Private addresses are allowed only when the instance allows them (FR-038).
- Count per organization must not exceed the instance limit, default 100, where 0 means unlimited (FR-053).

State transitions:

```text
            create
              │
              ▼
          ┌────────┐  disable   ┌──────────┐
          │ active │ ─────────► │ disabled │
          └────────┘ ◄───────── └──────────┘
              │  ▲     enable        │
       delete │  │ restore          │ delete
              ▼  │                  ▼
          ┌──────────────────────────────┐
          │ deleted (deleted_at set)     │ ──purge after N days──► removed
          └──────────────────────────────┘
```

Behavior by state (FR-016 to FR-018):
- `active`: accept and process deliveries.
- `disabled`: respond "gone", write nothing, enqueue nothing.
- `deleted`: accept and process deliveries (no gap on restore). Visible only under "Recently deleted".

## Table: `change_source_target_org`

| Column | Type | Notes |
| --- | --- | --- |
| `source_id` | bigint, FK to `change_source.id` | |
| `org_id` | bigint | Additional organization. The owning org is not stored here |

Primary key (`source_id`, `org_id`). Validation: the editing user must manage change sources in `org_id` (FR-043).

## Table: `change_event_detail`

| Column | Type | Notes |
| --- | --- | --- |
| `annotation_id` | bigint PK | The annotation row this detail belongs to. Joined in code, not by foreign key (R19) |
| `org_id` | bigint, indexed | |
| `source_uid` | varchar(40) | Source that accepted the delivery |
| `format` | varchar(16) | `github`, `gitlab`, `argocd`, `generic` |
| `raw_body` | mediumtext | Exact received body (FR-033). Max 256 KB (R24). Readable only with change-source read permission (FR-034) |
| `commit_refs` | text (JSON array) | At most 20 refs (FR-039). Each has provider host, repository, commit SHA |
| `enrichment` | text (JSON array) | Per commit: title, author, diff additions and deletions, pull request number and title, or error text |
| `enrichment_error` | varchar(2048), nullable | Provider response, first 2 KB (FR-039) |
| `created` | bigint | Unix ms. Receipt time (FR-021) |

## Annotation shape for a change event

Stored through `annotations.Repository` as an `annotations.Item`:

| Item field | Value |
| --- | --- |
| `OrgID` | Target organization (one annotation per target org, FR-042) |
| `DashboardID`, `DashboardUID`, `PanelID` | `0`, empty, `0`. Organization-level |
| `Text` | Delivery message |
| `Epoch` | Event time in Unix ms, or receipt time when none is usable (FR-025) |
| `EpochEnd` | Same as `Epoch` |
| `Tags` | `change`, `kind:<kind>`, `service:<name>`, `env:<name>`, `source:<uid>`, plus any other delivery label as `key:value` |
| `Data` | Small summary only: `kind`, `deploymentId`, `sourceName`, commit short SHA. No raw body, no secrets (FR-034) |

Notes:
- Event kinds: `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.changed`, `flag.changed`, `custom` (FR-022).
- A delivery without `service` gets no `service:` tag and matches every service (FR-024).
- Keys that Grafana uses internally (`kind`, `source`) are not overridable by delivery labels (spec Assumptions on quiet mode).

## Table: `change_deploy_window`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint PK autoincrement | |
| `source_id` | bigint | |
| `org_id` | bigint | Target org that holds the silence |
| `deployment_id` | varchar(190) | From the delivery (FR-026) |
| `service` | varchar(190) | Required to create a window (FR-047) |
| `silence_id` | varchar(64) | Alertmanager silence ID returned on creation |
| `started_at` | bigint | Unix ms |
| `ends_at` | bigint | Unix ms. Moved forward by repeated start events (FR-049) |
| `state` | varchar(16) | `open`, `expired`, `failed` |
| `end_reason` | varchar(16), nullable | `finished`, `failed`, `timeout`, `extended_ended` |

Indexes: unique (`source_id`, `org_id`, `deployment_id`) where `state = open` (or a unique key on the triple, with state updates in place); index (`ends_at`, `state`) for the expiry job.

State transitions:

```text
  start ─► open ──start (extend)──► open (ends_at = now + window)
             │
             ├── finished / failed ──► expired (silence expired now)
             ├── ends_at passed ─────► expired (timeout)
             └── silence creation failed ─► failed
```

A finish or failure with no open window is recorded on the event and changes nothing else (spec edge case). A start after the window has ended starts a new window and does not reopen the old one (spec edge case).

## Table: `change_job`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint PK autoincrement | |
| `kind` | varchar(24) | `fanout`, `enrich`, `quiet_start`, `quiet_expire` |
| `org_id` | bigint | Target organization for the job |
| `source_id` | bigint | |
| `payload` | text (JSON) | Annotation ID and job-specific data. No secrets |
| `status` | varchar(16) | `queued`, `running`, `done`, `failed` |
| `attempts` | int | Increments on each claim |
| `max_attempts` | int | Default 5 (R8) |
| `next_run_at` | bigint | Unix ms. Backoff applied on failure |
| `lease_until` | bigint, nullable | Set on claim; expired leases are reclaimable |
| `last_error` | varchar(1024), nullable | |
| `created`, `updated` | bigint | Unix ms |

Indexes: (`status`, `next_run_at`) for the claim query; (`org_id`, `status`) for per-org reporting.

State transitions:

```text
queued ──claim──► running ──ok──► done
  ▲                  │
  └──retry(backoff)──┤ error and attempts < max
                     └──error and attempts ≥ max──► failed
```

A failed `fanout` job for one organization does not block other organizations (FR-044, SC-009).

## Validation rules from the spec's requirements

| Rule | Where enforced |
| --- | --- |
| Unknown source uid returns "not found" (FR-016) | Ingest handler before parsing |
| Disabled source returns "gone" (FR-017) | Ingest handler before parsing |
| Failed authentication writes nothing (FR-015) | Ingest service before any write |
| Generic timestamp skew over 5 minutes is rejected (FR-013) | Generic authenticator |
| Event with no usable time uses receipt time (FR-025) | Ingest service |
| Quiet silence requires a service label (FR-047) | Quiet service before calling Alertmanager |
| Window length capped at 7200 s (FR-050) | Quiet service and source validation |
| Secret and token never returned after set (FR-005, FR-006) | Read DTO mapping |
| Raw body readable only with change-source read permission (FR-034) | Detail handler authorization |

## Retention

- Change annotations: instance annotation cleanup (spec Assumptions).
- `change_event_detail`: removed in the same cleanup pass when its annotation is gone (R19).
- `change_source` in `deleted` state: purged after the configured retention, default 30 days, along with its target-org rows and secrets (FR-019).
- `change_deploy_window`: closed windows older than 7 days are pruned by the expiry job.
- `change_job`: `done` rows older than 24 hours are pruned. `failed` rows are kept for 7 days for reporting.
