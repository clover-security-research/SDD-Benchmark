# Data Model: Change Events

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This model covers the four SQL tables and the annotation rows that carry events. Column names are the intended schema. Exact types are finalized in the migration for each database (SQLite, MySQL, PostgreSQL). Every table has `org_id` as the tenant key.

## Entities

### Change source (`change_source`)

A named connection between one or more tools and Grafana, owned by one org (FR-001).

| Column | Notes |
|---|---|
| `id` | Auto-increment primary key |
| `uid` | Globally unique, generated server-side, 16 random bytes encoded as base32 or hex. Appears in the ingest URL and in annotation tags. Not a credential. |
| `org_id` | Owning org. Never changes after creation (FR-025). |
| `name` | Required. Unique with `org_id` across all states, including deleted (see Constraints). |
| `type` | `github`, `gitlab`, `argocd` or `generic`. Used for setup instructions and the Argo CD path. Format for each delivery is still detected per delivery (FR-004). |
| `state` | `active`, `disabled`, `deleted`. Purged rows are removed, not kept as a state. |
| `default_labels` | JSON object of string to string. At most 20 labels in total after merge (see Validation). |
| `linked_dashboards` | JSON array of dashboard UIDs. |
| `linked_folders` | JSON array of folder UIDs. |
| `also_post_org_ids` | JSON array of org IDs (FR-023). Each must be an org the saving user is Org Admin in. |
| `quiet_during_deploys` | Boolean, default `false` (FR-018). |
| `deploy_window_minutes` | Integer, default 15, range 1 to 120 (FR-019). |
| `enrichment_enabled` | Boolean, default `true`. Enrichment also requires instance-level enrichment on (FR-035). |
| `created_by`, `updated_by` | User IDs, audit only. Not used for ownership (FR-025). |
| `created`, `updated` | Timestamps (UTC). |
| `deleted_at` | Timestamp, set when state becomes `deleted`. Null otherwise. |

**Constraints**
- `UNIQUE (org_id, name)` across all rows. This follows the Edge Cases rule that creation is refused while a deleted source holds the name. It is stricter than the Assumptions wording (see plan.md, Security).
- `UNIQUE (uid)`.
- Maximum non-deleted sources per org is `max_sources_per_org` (FR-046), checked at create and at restore. Deleted rows do not count.

### Change source secret (`change_source_secret`)

Secret material for one source. Kept in a separate table so that no query that reads `change_source` can return it (FR-015).

| Column | Notes |
|---|---|
| `id` | Primary key |
| `org_id` | Tenant key |
| `source_id` | Foreign key to `change_source.id`, cascade delete |
| `kind` | `signing_current`, `signing_previous`, `enrichment_token`, `argocd_credential` |
| `ciphertext` | Encrypted with the secrets service (`pkg/services/secrets`). Never stored in plaintext. |
| `lookup_hash` | SHA-256 of the plaintext credential. Set only for `argocd_credential`. Unique where not null. |
| `expires_at` | Set for `signing_previous` to rotation time plus 24 h (FR-003). Null otherwise. |
| `created` | Timestamp |

**Constraints**
- At most one row per `(source_id, kind)` for `signing_current`, `enrichment_token` and `argocd_credential`. At most one `signing_previous`, which is replaced on the next rotation.
- `UNIQUE (lookup_hash)` where not null. This makes Argo CD credential lookup a single indexed read (research.md, decision 4).

**Who can read it**: Only the source management API, and only for users with `changesources:read`. No annotation read path touches this table.

### Change event detail (`change_event_detail`)

One row per stored annotation. Holds everything about an event that is not a marker.

| Column | Notes |
|---|---|
| `id` | Primary key |
| `org_id` | Tenant key |
| `annotation_id` | Foreign key to `annotation.id`, unique. Cascade delete with the annotation. |
| `source_uid` | The source that delivered it. Non-secret. |
| `format` | `github`, `gitlab`, `argocd`, `generic` |
| `kind` | One of the FR-007 kinds |
| `deployment_id` | Optional string, max 128 characters |
| `received_at` | Time Grafana received the delivery (US3) |
| `raw_body` | Exact body as received, up to 5 MiB. No headers are stored (spec Assumptions). |
| `labels` | JSON, the merged labels after FR-008 |
| `commit_refs` | JSON array of `{ host, repository, commit }`, at most 20 entries (FR-033) |
| `enrichment_status` | `none`, `pending`, `done`, `error`, `skipped` |
| `enrichment` | JSON with commit title, author, additions, deletions, PR or MR number and title (FR-029) |
| `enrichment_error` | Text, the first 2 KB of a non-success provider response, or the explanatory error for a skipped host (FR-032) |
| `silence_error` | Text, set when a silence could not be created (Edge Cases) |

**Reads**: `GET /api/change-events/{annotationId}` checks `annotations:read` on the annotation, then returns this row. The raw body is shown pretty-printed by the frontend (FR-011). It is never rendered as HTML.

### Deploy window (`change_deploy_window`)

The open period during which alerts are silenced for one deployment in one org (spec Key Entities).

| Column | Notes |
|---|---|
| `id` | Primary key |
| `org_id` | Target org. One row per target org. |
| `source_id` | Foreign key to `change_source.id` |
| `deployment_id` | String, max 128 characters |
| `ends_at` | Timestamp. Extended to `now + window` on each `deploy.started` (FR-021). |
| `silence_id` | Alertmanager silence ID. Null if the silence could not be created (Edge Cases). |
| `closed_at` | Set when `deploy.finished` or `deploy.failed` expires the window. |
| `created`, `updated` | Timestamps |

**Constraints**
- `UNIQUE (org_id, source_id, deployment_id)`. This is the guarantee in the Edge Cases section for concurrent starts.
- An expired or closed window with the same key is reused: a new `deploy.started` after expiry opens a window again (Edge Cases).

### Annotation marker (existing `annotation` row)

Written once per target org per accepted event. Fields as used by this feature:

| Field | Value |
|---|---|
| `org_id` | Target org |
| `dashboard_id` / `dashboard_uid` | Empty. Events are org-wide markers. |
| `text` | Event message, truncated to the annotation limit |
| `epoch` / `epoch_end` | Event time. `epoch_end` equals `epoch` for point events. |
| `tags` | `change`, `source:<uid>`, `kind:<kind>`, then one `key:value` per label (max 20 labels), plus `deployment:<id>` when present |

The `change` tag is what the Changes query and Explore search use (FR-012). Labels and tags use the existing annotation tag format.

## Derived and in-memory state (not persisted)

| Item | Where | Lifetime |
|---|---|---|
| Ingest queue | Worker package | In memory, bounded. Lost on restart (research.md, decision 6). |
| Rate limiter bucket per source UID | Ingest package | In memory, per instance. |
| Enrichment cache entries | Enrichment package | 24 h TTL, bounded LRU, per instance. |
| Format detection result | Ingest package | Per request. |

## State transitions

### Source

```text
          create
            │
            ▼
        ┌────────┐   disable    ┌──────────┐
        │ active │ ───────────► │ disabled │
        └────────┘ ◄─────────── └──────────┘
          │  ▲        enable          │
   delete │  │ restore                │ delete
          ▼  │                        ▼
        ┌──────────────────────────────┐
        │ deleted (deleted_at set)     │
        └──────────────────────────────┘
          │  retention elapsed (30 d)
          ▼
        purged (row and secrets removed)
```

| From | Action | To | Ingest behavior |
|---|---|---|---|
| (none) | create | `active` | Accepts deliveries |
| `active` | disable | `disabled` | `410 Gone` for every delivery; no event stored (FR-026) |
| `disabled` | enable | `active` | Accepts again |
| `active` or `disabled` | delete | `deleted` | Accepts and processes deliveries (FR-028) |
| `deleted` | restore | `active` | Refused if name is taken or source limit is reached |
| `deleted` | retention elapsed | purged | Unknown source, `404` |

### Signing secret

```text
signing_current ──rotate──► signing_current (new)  +  signing_previous (old, expires_at = now + 24h)
signing_previous ──expires_at passed──► removed (verification no longer accepts it)
```

### Deploy window

```text
(none) ──deploy.started──► open (ends_at = now + window, silence created)
open ──deploy.started (same deployment, before end)──► open (ends_at extended, silence updated)
open ──deploy.finished | deploy.failed──► closed (silence ends now)
open ──ends_at passed──► expired (silence ends at ends_at)
closed | expired ──deploy.started (same deployment)──► open (new window, new silence)
```

## Validation rules

| Rule | Source | Behavior |
|---|---|---|
| Source `name` non-empty, at most 100 characters, unique per org across all states | FR-001, Edge Cases | `409 Conflict` on create or restore |
| `type` in the four allowed values | FR-001 | `400` on create |
| `deploy_window_minutes` between 1 and 120 | FR-019 | `400` otherwise |
| `also_post_org_ids` each an org the saving user is Org Admin in | Spec Assumptions | `403` for the first failing org |
| Merged labels at most 20 entries; label key and value length and characters (keys `[a-zA-Z0-9_.-]`, values up to 128 characters) | Constraints, tag limit | Delivery rejected with `400`, logged, nothing stored |
| Label value `*` is not allowed | Changes query | `400` |
| Generic timestamp within ±5 minutes | FR-014, Edge Cases | `401` as a replay |
| Raw body at most 5 MiB | Constraints | `413` |
| Body valid for its detected format | Edge Cases | `400`, logged, nothing stored |
| Event `kind` in the FR-007 list | FR-007 | Only mapped kinds are stored (see mapping) |

## Event mapping (proposed, for review)

The spec sets the event kinds (FR-007) and leaves the payload mapping to planning. The mapping below is a proposal for review against each tool's current payloads. Unmapped events are acknowledged with `202` and dropped (FR-006).

### GitHub

| Event | Condition | Kind | Labels from payload |
|---|---|---|---|
| `deployment_status` | state `in_progress` or `queued` | `deploy.started` | `env` from `environment`, `service` from repository name unless set by default labels, `deployment` from deployment ID |
| `deployment_status` | state `success` | `deploy.finished` | as above |
| `deployment_status` | state `failure` or `error` | `deploy.failed` | as above |
| `push` | `ref` equals default branch | `custom` with label `event=push` | `repo`, `commit` |
| Anything else | | Dropped, `202` | |

`workflow_run` is not mapped in this release (spec Assumptions).

### GitLab

| Event | Condition | Kind |
|---|---|---|
| Deployment hook | status `running` or `created` | `deploy.started` |
| Deployment hook | status `success` | `deploy.finished` |
| Deployment hook | status `failed` or `canceled` | `deploy.failed` |
| Push hook | `ref` equals default branch | `custom` with label `event=push` |
| Anything else | | Dropped, `202` |

### Argo CD

Argo CD notifications are sent by templates the user configures. The plan expects a JSON body with `app` and an operation phase.

| Phase | Kind |
|---|---|
| `Running` | `deploy.started` |
| `Succeeded` | `deploy.finished` |
| `Failed` or `Error` | `deploy.failed` |
| Other | Dropped, `202` |

Labels: `service` and `env` come from the app's labels when present, otherwise from the source's default labels. `deployment` is the app name plus revision.

### Generic

The body carries `kind` (one of the FR-007 values), `time` (RFC 3339, optional, defaults to receive time), `message`, optional `deployment_id`, `labels`, `links`, `commit_refs`. An unknown kind is rejected with `400` and logged.

## Relationships

```text
change_source 1 ── * change_source_secret
change_source 1 ── * change_deploy_window
annotation    1 ── 0..1 change_event_detail
change_source 1 ── * annotation (via source:<uid> tag; no foreign key, because annotations are the shared store)
```
