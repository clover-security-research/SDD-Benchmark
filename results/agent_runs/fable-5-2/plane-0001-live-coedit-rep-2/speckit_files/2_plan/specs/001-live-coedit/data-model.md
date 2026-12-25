# Data Model: Live Co-edit

**Feature**: `001-live-coedit` | **Date**: 2026-12-25 | Decisions referenced as R-n are sections of [research.md](./research.md).

Three kinds of state: durable (Postgres, `apps/api/plane/db/models/`), ephemeral (Redis and live
process memory), and device-local (browser IndexedDB). All durable changes go in **one** migration
in the `db` app, generated with `makemigrations` (which also rewrites `migrations_lockfile.txt`).

## Durable entities

### Page (existing, unchanged schema)

`apps/api/plane/db/models/page.py`. Relevant fields: `workspace`, `owned_by`, `access`
(0 public / 1 private), `is_locked`, `archived_at`, `deleted_at`, `description_binary` (Yjs
state), `description_html`, `description_json`.

Derived **page state** used by this feature (not stored):

| State | Condition | Effect on sessions |
|-------|-----------|--------------------|
| active | none of the below | per-user access applies |
| locked | `is_locked` | everyone at most `view` |
| archived | `archived_at` set | everyone at most `view` |
| deleted | page, its project, or its project link soft-deleted | all sessions end; access `none` |

Rules:

- `description_*` hold the page's own content and embed **references** only (FR-030).
- With the flag on, `description_*` are written only through the internal store route (R-7), which
  also sets `updated_by` to the most recent contributor.

### PageVersion (existing, extended)

| Field | Type | Notes |
|-------|------|-------|
| `workspace`, `page`, `owned_by`, `last_saved_at`, `description_binary`, `description_html`, `description_json`, `description_stripped`, `sub_pages_data` | existing | `last_saved_at` is the capture time; `owned_by` is the actor for restore kinds, otherwise the most recent contributor |
| `kind` | char(20), default `auto` | `auto` (interval), `idle`, `pre_restore`, `restore`, `pre_resync`; legacy rows are `auto` |
| `contributor_ids` | array of UUID, default empty | authenticated accounts whose changes were accepted since the previous version (FR-012, FR-034) |
| `state_hash` | char(64), blank | SHA-256 of `description_binary`; used to skip duplicate captures (FR-040) |
| `restored_from` | FK → PageVersion, null, `SET_NULL` | set on `restore` rows (FR-036, US5-7) |

Rules:

- Created only inside a transaction that holds a row lock on the page; skipped when `state_hash`
  equals the latest version's (FR-040).
- `restored_from.page_id` must equal `page_id` (FR-038); enforced in the restore service, tested.
- Index: `(page, -last_saved_at)`.
- Retention (R-11): flag-enabled workspaces — delete when older than
  `PAGE_VERSION_RETENTION_DAYS` (≥ 90) **and** not among the page's newest 20. Other workspaces —
  today's newest-20 rule. Hard-deleting a page cascades (FR-039).

Lifecycle of a restore:

```text
request ─► access re-check (edit, page active, same page/workspace)
        ─► [page lock] pre_restore version ─► restored content applied as a live edit
        ─► restore version (restored_from, owned_by = actor) ─► audit event
```

### PageExportTemplate (new)

`apps/api/plane/db/models/page.py` (workspace-scoped, soft-deletable like other models).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → Workspace, CASCADE | isolation boundary (FR-058) |
| `name` | char(255) | unique per workspace among non-deleted rows |
| `definition` | JSON | must validate against [contracts/export-template.schema.json](./contracts/export-template.schema.json) |
| `schema_version` | small int | `1` |
| `created_by`, `updated_by`, timestamps, `deleted_at` | from base model | |

Validation on save (FR-047, FR-049): closed schema (unknown keys/elements/fields rejected with the
path of the offending item); serialized size ≤ 64 KiB; ≤ 200 elements; image elements reference an
uploaded asset of the **same workspace** by id. Write access: workspace admins, and only when the
workspace has the `export_templates` entitlement (R-12). Read/select: any workspace member.

### CoeditAuditEvent (new)

`apps/api/plane/db/models/page.py`, table `coedit_audit_events`. Append-only.

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → Workspace, CASCADE | |
| `page` | FK → Page, null, `SET_NULL` | |
| `actor` | FK → User, null, `SET_NULL` | null when the actor could not be identified |
| `event_type` | char(40) | see below |
| `metadata` | JSON | only the keys allowed for the event type; never page content |
| `source` | char(10) | `api` or `live` |
| `created_at` | datetime, indexed | |

| `event_type` | Allowed `metadata` keys |
|--------------|-------------------------|
| `join_refused` | `reason`, `count` (collapsed repeats) |
| `session_ended` | `reason` (`access_revoked`, `access_downgraded`, `sign_in_ended`, `account_deactivated`, `page_deleted`, `unverifiable`, `abuse`) |
| `resync_rejected` | `reason` |
| `version_restored` | `version_id`, `pre_restore_version_id` |
| `export_requested` / `export_completed` / `export_failed` | `export_id`, `template_id`, `reason` |
| `template_created` / `template_updated` / `template_deleted` | `template_id`, `name` |
| `image_fetch_blocked` | `export_id`, `reason` (category only; the address is reduced to scheme + host) |

Indexes: `(workspace, -created_at)`, `(page, -created_at)`. Retention:
`COEDIT_AUDIT_RETENTION_DAYS` (default 180), nightly cleanup. Readable by workspace admins only.

## Ephemeral state (Redis / live memory)

Nothing here is written to Postgres. Redis keys are namespaced `coedit:` and keyed by page id
(globally unique), so one workspace's state cannot collide with another's.

| Entity | Where | Shape | Lifetime |
|--------|-------|-------|----------|
| **Live session** | live memory, per connection | `{userId, sessionCookie, workspaceSlug, pageId, projectId, access: view\|edit, verifiedAt, coeditPhase, boundClientIds, buckets, strikes, embedWatches}` | the connection; `access` valid only while `now − verifiedAt` is under the re-check bound (R-5) |
| **Participant count** | Redis sorted set `coedit:participants:{pageId}` | connection id → heartbeat time | entries expire 45 s after last heartbeat |
| **Presence** | Yjs awareness (live memory, relayed via Redis) | `{user: {id, name, avatar_url}, cursor, section}` — `user` set by the server | removed on disconnect, at 25 s stale, or on access removal |
| **Recent activity** | Redis hash `coedit:recent:{pageId}` | user id → `{name, avatar_url, section, lastActiveAt}` | entries > 5 min pruned on read; key expires 5 min after last write |
| **Update log** | Redis list `coedit:wal:{pageId}` | accepted Yjs updates since last successful store | trimmed after each store; capped; 24 h expiry |
| **Contributors since last store / version** | live memory per document (mirrored in the store request) | set of user ids | reset on store / on version |
| **Restore lock** | Redis lock `coedit:restore:{pageId}` | — | duration of one restore |
| **Export counters** | Redis `coedit:export:{user\|ws}:{id}` | concurrent count + sliding window | window length |
| **Catch-up cursor** | Redis `coedit:catchup:{token}` | `{userId, pageId, bytes, offset}` | 2 min |
| **Embed watch** | live memory per connection | signed token → `{ref, exp}` | ≤ 60 s, renewed by re-resolving |
| **Request nonce** | Redis `coedit:nonce:{nonce}` | — | 120 s |

### Session access transitions

```text
            join (verified)                     re-check / push event
 (none) ───────────────────► view ◄───────────────────────────► edit
    ▲                          │                                  │
    │   none / signed out /    │                                  │
    └──── deactivated / page deleted (close, presence removed) ◄──┘

 unverifiable for 45 s ─► forced view;  for 55 s ─► closed
 page locked or archived ─► every session capped at view
```

A session's access never exceeds the latest verified result, and no result is used for longer
than 60 seconds (FR-010).

## Device-local state (IndexedDB, per browser profile)

| Store | Key | Content | Rules |
|-------|-----|---------|-------|
| Page document | `plane-coedit:{userId}:{pageId}` | Yjs updates (via `y-indexeddb`) | only opened for the signed-in account that owns it (FR-025) |
| Unsynced index | `plane-coedit-meta:{userId}` | page id → `{workspaceSlug, since, dirty}` | drives the unsynced indicator and the sign-out warning |
| Quarantine | `plane-coedit-quarantine:{userId}:{pageId}:{timestamp}` | snapshot of refused local content + reason | never synced; removed only by the user (FR-024) |

Offline queue transitions: `clean → dirty` (local edit while not synced) → `clean` (server
acknowledged) or → `quarantined` (reconnect verified as not `edit`, or page not editable).

## Document content (Yjs / TipTap schema)

| Node | Attributes | Stored content |
|------|-----------|----------------|
| `issue-embed-component` (existing) | `id`, `entity_identifier`, `entity_name`, `project_identifier`, `workspace_identifier` | none |
| `page-embed-component` (new) | `id`, `entity_identifier` (page id), `entity_name: "page"` | none |

Both are atoms. Resolved source content exists only in the memory of the client (or export worker)
that requested it for a specific principal (FR-028, FR-030).

## Configuration (all environment-overridable, R-3 and spec "Limits not fixed")

| Setting | Default | Read by |
|---------|---------|---------|
| `FEATURE_COEDIT`, `FEATURE_COEDIT_WORKSPACES`, `FEATURE_COEDIT_PHASE` | `0`, empty, `7` | api |
| `COEDIT_EXPORT_TEMPLATES` | `1` | api |
| `PAGE_VERSION_RETENTION_DAYS` (min 90) | 90 | api |
| `COEDIT_AUDIT_RETENTION_DAYS` | 180 | api |
| `COEDIT_EXPORT_USER_CONCURRENT` / `_USER_PER_10MIN` / `_WORKSPACE_CONCURRENT` / `_WORKSPACE_PER_10MIN` | 2 / 10 / 10 / 100 | api |
| `COEDIT_EMBED_MAX_DEPTH` / `COEDIT_EMBED_MAX_SOURCES` | 3 / 100 | api |
| `COEDIT_ACCESS_RECHECK_SECONDS` (max 45) | 30 | live |
| `COEDIT_MAX_PARTICIPANTS` (min 25) | 100 | live |
| `COEDIT_MAX_DOC_BYTES` | 4 MiB | live |
| `COEDIT_MAX_MESSAGE_BYTES` | 2 MiB | live |
| `COEDIT_RATE_UPDATES_PER_SEC` / `_PRESENCE_PER_SEC` / `_STATELESS_PER_SEC` | 50 / 20 / 5 | live |
| `COEDIT_VERSION_INTERVAL_SECONDS` (max 600) | 480 | live |
| `COEDIT_EXPORT_TIMEOUT_SECONDS` / `_MAX_BYTES` / `_WORKERS` | 60 / 50 MiB / 2 | live |
| `COEDIT_IMAGE_MAX_BYTES` / `_TIMEOUT_SECONDS` / `_MAX_PIXELS` / `_MAX_COUNT` | 10 MiB / 8 / 40 MP / 100 | live |
| `COEDIT_ASSET_ORIGINS` | derived from storage config | live |
| `COEDIT_CATCHUP_CHUNK_BYTES` / `_MAX_INCREMENTAL_BYTES` / `_PER_MIN` | 256 KiB / 1 MiB / 30 | live |
| `LIVE_SERVER_SECRET_KEY` | none (required; placeholders refused when the flag is on) | api, live |
