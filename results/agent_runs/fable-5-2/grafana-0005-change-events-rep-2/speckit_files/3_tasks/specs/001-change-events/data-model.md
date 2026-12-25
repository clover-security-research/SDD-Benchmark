# Data Model: Change Events

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

New tables are added by one migration file, `pkg/services/sqlstore/migrations/change_events_mig.go`,
registered in `migrations.go`. Change events themselves are rows in the existing `annotation`
table (written through `annotations.Repository`); no change is made to that table.

Column types are logical; the migration uses the repository's `Migrator` column types so the same
definition works on SQLite, MySQL and PostgreSQL.

## change_source

One row per source. Belongs to exactly one organization (FR-001, FR-012).

| Column | Type | Notes |
|---|---|---|
| id | bigint, PK, auto-increment | internal |
| org_id | bigint, not null | owning organization |
| uid | varchar(40), not null | server-generated; globally unique (appears in the ingest URL) |
| name | varchar(190), not null | unique per org among non-deleted sources |
| type | varchar(20), not null | `github` \| `gitlab` \| `argocd` \| `generic` |
| accepted_formats | text (JSON array), not null | subset of the four formats, at least one; defaults to `[type]` |
| default_labels | text (JSON object) | same limits as event labels; no `change_` keys |
| linked_dashboards | text (JSON) | dashboard UIDs and folder UIDs |
| state | varchar(20), not null | `active` \| `disabled` \| `deleted` |
| state_before_delete | varchar(20) | restored state |
| deleted_at | timestamp, null | set when state becomes `deleted` |
| secure_signing_secret | blob, not null | encrypted |
| secure_prev_signing_secret | blob, null | encrypted; valid until `prev_signing_secret_expires` |
| prev_signing_secret_expires | timestamp, null | |
| secure_argocd_token | blob, null | encrypted; present only while `argocd` is an accepted format |
| secure_prev_argocd_token | blob, null | encrypted |
| prev_argocd_token_expires | timestamp, null | |
| secure_enrichment_token | blob, null | encrypted; write-only through the API |
| quiet_enabled | bool, not null, default false | Quiet during deploys |
| quiet_window_seconds | int, not null, default 900 | 60 … 7200 |
| provenance | varchar(20), not null, default `` | `` (API/UI) \| `file` |
| version | int, not null | optimistic concurrency on update |
| created, updated | timestamp | |
| created_by, updated_by | bigint | informational only; never used for authorisation |

Indexes: unique `(uid)`; unique `(org_id, name, deleted_at)`; `(org_id, state)`; `(state, deleted_at)`.

Validation (service layer, for API, UI and provisioning alike):

- name 1–190 characters, trimmed; unique in the org among non-deleted sources; restore with a
  taken name requires a new name.
- `accepted_formats` non-empty, values from the enum. Adding `argocd` generates an Argo CD token;
  removing it clears current and previous tokens.
- `default_labels`: at most 64, keys and values ≤ 256 characters, keys must not start with `change_`.
- `quiet_window_seconds` between 60 and 7200.
- Count of non-deleted sources per org ≤ `max_sources_per_org` (0 = unlimited) on create and restore.
- `provenance = file` rows reject every API mutation, including rotation, delete and restore.

State transitions:

```text
            create
              │
              ▼
   ┌──── active ◄────── enable ────── disabled ◄──┐
   │        │ ──────── disable ────────►  │        │
   │      delete                       delete      │
   │        ▼                             ▼        │
   │     deleted (state_before_delete remembered)  │
   │        │ ── restore (≤ retention) ────────────┘ (back to remembered state)
   │        │
   │        └── retention elapsed ──► row and credentials removed permanently
```

Leaving `active`, and turning `quiet_enabled` off, expire the source's open deploy windows.

## change_source_enrichment_host

Approved enrichment hosts of a source (FR-035).

| Column | Type | Notes |
|---|---|---|
| id | bigint, PK | |
| source_id | bigint, not null | → change_source.id |
| scheme | varchar(5), not null | `https`, or `http` only when `allow_insecure` |
| host | varchar(253), not null | lower-case host name or IP literal |
| port | int, not null | explicit; default for the scheme filled in on save |
| provider | varchar(20), not null | `github` \| `gitlab` |
| allow_insecure | bool, not null, default false | |

Unique `(source_id, scheme, host, port)`. At most 20 per source. The public GitHub and GitLab
services are not stored; they are implied by `accepted_formats`.

## change_source_target

"Also post to" organizations (FR-040).

| Column | Type | Notes |
|---|---|---|
| source_id | bigint, not null | → change_source.id |
| org_id | bigint, not null | target organization; never the owning org |
| added_by | bigint | informational |
| created | timestamp | |

Primary key `(source_id, org_id)`; index `(org_id)` for the inbound view. At most 100 per source.
Rows are added only after the permission check in research R10 (or by file provisioning).

## change_delivery

Durable queue of authenticated, accepted deliveries awaiting processing (FR-022), also used for
duplicate detection.

| Column | Type | Notes |
|---|---|---|
| id | bigint, PK, auto-increment | processing order |
| source_id | bigint, not null | |
| event_uid | varchar(40), not null | generated at acceptance; returned in the 202 response |
| format | varchar(20), not null | |
| dedupe_key | varchar(80), not null | tool delivery ID, or digest (research R7) |
| is_test | bool, not null | set by the server only |
| headers | text (JSON) | allow-listed headers only |
| body | mediumblob | exact bytes received, ≤ 1 MB |
| received_at | timestamp, not null | |
| status | varchar(12), not null | `pending` \| `done` \| `failed` |
| attempts | int, not null, default 0 | |
| claimed_until | timestamp, null | worker lease |

Unique `(source_id, dedupe_key)`; index `(status, id)`. `done` rows have `body` cleared and are
purged after 24 h.

## change_event

Restricted detail of a recorded event. Readable only with `changesources:read` in `owner_org_id`.

| Column | Type | Notes |
|---|---|---|
| id | bigint, PK | |
| uid | varchar(40), not null, unique | same value as the `change_event:<uid>` tag and `data.eventUid` |
| owner_org_id | bigint, not null | org of the source at the time of recording |
| source_id | bigint, not null | kept after the source is purged |
| source_uid | varchar(40), not null | |
| format | varchar(20), not null | |
| kind | varchar(20), not null | |
| deployment_id | varchar(256), null | |
| event_time | timestamp, not null | |
| received_at | timestamp, not null | |
| is_test | bool, not null | |
| raw_headers | text (JSON) | allow-listed headers |
| raw_body | mediumblob | exact body received |
| enrichment_status | varchar(30), not null | `none` \| `pending` \| `ok` \| `partial` \| `failed` \| `skipped_host_not_approved` \| `skipped_disabled` |
| enrichment_error | text, null | status code and ≤ 2 KB of sanitised provider text |
| window_note | varchar(255), null | why no window was opened / extension refused / silence failed |

Index `(owner_org_id, source_id, event_time)`.

## change_event_target

Where an event was written, for idempotent processing and cleanup.

| Column | Type | Notes |
|---|---|---|
| event_id | bigint, not null | → change_event.id |
| org_id | bigint, not null | |
| annotation_id | bigint, not null | ID returned by the annotations repository |

Primary key `(event_id, org_id)`.

## change_deploy_window

Link between a deployment and the silence it opened (FR-046–FR-051).

| Column | Type | Notes |
|---|---|---|
| id | bigint, PK | |
| org_id | bigint, not null | org whose Alertmanager holds the silence |
| source_id | bigint, not null | |
| deployment_id | varchar(256), not null | |
| silence_id | varchar(64), null | null for a tombstone (finished seen first) |
| opened_at | timestamp, null | first open; ceiling = opened_at + 24 h |
| ends_at | timestamp, null | |
| closed_at | timestamp, null | set when expired by an event, by lifecycle, or swept after `ends_at` |
| last_event_time | timestamp, not null | for out-of-order handling |

Unique `(org_id, source_id, deployment_id)`; index `(source_id, closed_at)`.

Transitions (all inside one transaction on the row):

| Current | Event | Result |
|---|---|---|
| none | `deploy.started` (eligible) | create silence; row open, `ends_at = now + window` |
| open | `deploy.started` | update same silence, `ends_at = min(now + window, opened_at + 24 h)` |
| open, at ceiling | `deploy.started` | no change; note on event |
| open | `deploy.finished` / `deploy.failed` | expire silence; `closed_at = now` |
| none | `deploy.finished` / `deploy.failed` | tombstone row, closed, `last_event_time = event time` |
| closed | `deploy.started` with event time ≤ `last_event_time` | no change |
| closed | `deploy.started` with later event time | new silence; row reopened, `opened_at` reset |
| open | source disabled / deleted / option off / target removed / org removed | expire silence; `closed_at = now` |

Eligible means: source `quiet_enabled`, not a test event, non-empty deployment identifier, non-empty
`service` label. Matchers are built only from event labels without the `change_` prefix and must
contain `service`.

## Change event as an annotation (existing `annotation` table)

Written with `annotations.Repository.Save`, one per target org:

| Annotation field | Value |
|---|---|
| OrgID | owning org or a stored target org |
| DashboardUID / PanelID | empty (organization annotation) |
| Epoch / EpochEnd | event time |
| Text | server-composed, HTML-escaped summary |
| Tags | `change`, `change_kind:<kind>`, `change_source:<uid>`, `change_event:<uid>`, optional `service:<v>`, `env:<v>` |
| Data | see below |

`Data` (public to annotation readers — nothing restricted goes here):

```text
eventUid, kind, deploymentId?, message, labels{}, links[{title,url}],
commits[{sha, repo, title?, author?, additions?, deletions?, pr?{number,title,url}}],
commitsSkipped?, source{uid, name, ownerOrgId}, format, receivedAt, test,
enrichment: "none" | "pending" | "ok" | "partial" | "failed" | "skipped",
deployWindow?: "opened" | "extended" | "closed" | "not_opened"
```

## Derived / in-memory state

- Per-source rate limiters and failed-authentication counters: bounded LRU, per instance.
- Enrichment cache: `remotecache`, 24 h, key `(scope, host, repository, sha)`.

## Mapping to spec entities

| Spec entity | Storage |
|---|---|
| Change source | `change_source`, `change_source_enrichment_host`, `change_source_target` |
| Delivery | `change_delivery` (accepted ones only; rejected deliveries are never stored) |
| Change event | `annotation` rows + `change_event` + `change_event_target` |
| Enrichment result | public fields in annotation `Data.commits`; errors in `change_event.enrichment_error` |
| Deploy window | `change_deploy_window` |
| Approved enrichment host | `change_source_enrichment_host` |
