# Phase 1 Data Model: Live Co-edit

**Feature**: `001-live-coedit-offline-sync` | **Date**: 2026-11-26 | Decisions referenced as R§n are in [research.md](./research.md).

Persistent models live in `apps/api/plane/db/models/` (Django, PostgreSQL). Every new model extends `BaseModel` or `WorkspaceBaseModel`, which gives a UUID `id`, `created_at`/`updated_at`, `created_by`/`updated_by` and soft-delete `deleted_at`. Migrations are generated with `uv run python manage.py makemigrations db -n <name>`, which also updates `migrations_lockfile.txt`.

Ephemeral state lives in `apps/live` memory or Redis, and device state lives in browser IndexedDB. Both are listed after the persistent models.

---

## 1. Persistent (PostgreSQL)

### 1.1 `PageDocumentState` (new): spec entity "Page document" (server-side metadata)

One row per page that has been co-edited. It holds the page's server version and its compaction watermarks, so `Page` itself stays narrow.

| Field | Type | Notes |
|-------|------|-------|
| `page` | OneToOne → `Page` (CASCADE, `related_name="document_state"`) | |
| `workspace` | FK → `Workspace` (CASCADE) | from `WorkspaceBaseModel` |
| `version` | `BigIntegerField`, default 0 | highest `seq` durably logged; monotonic |
| `snapshot_seq` | `BigIntegerField`, default 0 | seq covered by `Page.description_binary` |
| `min_retained_seq` | `BigIntegerField`, default 0 | lowest seq still in `PageUpdate`; catch-up `since` below this → full mode |
| `last_activity_at` | `DateTimeField`, null | |

**Validation**:
- `version >= snapshot_seq >= 0`
- `min_retained_seq <= snapshot_seq + 1`

**Write rules**: only the internal HMAC endpoints update this row, through `select_for_update` and `F()` increments. `version` never decreases.

### 1.2 `PageUpdate` (new): spec entities "Change" and "Change log"

| Field | Type | Notes |
|-------|------|-------|
| `page` | FK → `Page` (CASCADE, `related_name="coedit_updates"`) | |
| `workspace` | FK → `Workspace` (CASCADE) | |
| `seq` | `BigIntegerField` | server version at which accepted |
| `actor` | FK → `User` (SET_NULL, null) | authenticated session user (FR-006); never derived from payload |
| `update` | `BinaryField` | raw Yjs update, ≤ 8 MiB (R§2) |
| `byte_size` | `IntegerField` | for catch-up pagination |
| `accepted_at` | `DateTimeField` | live-server timestamp |
| `origin` | `CharField(16)` choices `live`, `restore` | |

**Constraints and indexes**:
- `UniqueConstraint(page, seq)`. Duplicate inserts from WAL replay go through `ON CONFLICT DO NOTHING` (`bulk_create(ignore_conflicts=True)`), which keeps resync idempotent (FR-022).
- `Index(page, seq)`.
- `Index(accepted_at)` for compaction.

**Retention**: at least 30 days. Rows are deleted only when `accepted_at < now-30d` **and** `seq <= snapshot_seq` (R§3).

**Not soft-deleted**: hard-deleted by compaction. `BaseModel`'s soft-delete fields are ignored, and a plain `models.Model` with UUID pk is used to avoid the overhead.

### 1.3 `PageVersion` (extended): spec entity "Page version"

Existing fields are kept (`page`, `workspace`, `last_saved_at`, `owned_by`, `description_binary/html/json/stripped`, `sub_pages_data`). New fields:

| Field | Type | Notes |
|-------|------|-------|
| `kind` | `CharField(16)` choices `legacy`, `periodic`, `idle`, `restore`, `pre_restore`; default `legacy` | |
| `seq` | `BigIntegerField`, null | server version captured |
| `contributors` | `JSONField(list[uuid str])`, default `[]` | distinct `PageUpdate.actor` since previous version (FR-041) |
| `restored_from` | FK → self (SET_NULL, null) | for `kind=restore` |
| `restored_by` | FK → `User` (SET_NULL, null) | for `kind=restore` |

**Rules**:
- Stored content holds embed **references only**. `coeditEmbed` nodes serialize without content (FR-044, R§8).
- `owned_by` is the restorer for `restore`. For `periodic`/`idle`/`pre_restore` it is the most recent contributor, which keeps the NOT NULL FK satisfied.
- Retention: with the flag on, versions older than `COEDIT_VERSION_RETENTION_DAYS` (default and minimum 90) are pruned and the 20-cap is skipped. Deleted with the page through the CASCADE FK (FR-045).
- New index: `Index(page, -last_saved_at)`.

**State transitions**:

```text
(page edited) ──10 min activity──▶ periodic
(page edited) ──2 min idle───────▶ idle
restore request ─▶ pre_restore (snapshot of current) ─▶ apply ─▶ restore (records restored_from, restored_by)
```

### 1.4 `ExportTemplate` (new): spec entity "Export template"

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` (CASCADE, `related_name="export_templates"`) | |
| `name` | `CharField(255)` | unique per workspace among non-deleted |
| `description` | `TextField`, blank | |
| `definition` | `JSONField` | must validate against [contracts/export-template.schema.json](./contracts/export-template.schema.json) |
| `logo_asset` | FK → `FileAsset` (SET_NULL, null) | must be in the same workspace, with `entity_type=EXPORT_TEMPLATE_LOGO` |
| `schema_version` | `PositiveSmallIntegerField`, default 1 | |

**Validation (FR-065)**: JSON-Schema validation (`jsonschema` with Draft 2020-12) in `ExportTemplateSerializer`. Errors come back as `[{path, reason}]`.
- No key outside the schema is allowed.
- Field tokens come only from `page_title | export_date | authors | workspace_name | project_name`, plus the layout-only counters `page_number | total_pages`.
- Colors are `^#[0-9A-Fa-f]{6}$`, fonts come from an enum, and numbers are bounded.
- Text is at most 500 chars per segment, and at most 64 KiB for the whole definition.

**Permissions**: create/update/delete need workspace `ADMIN`. List/retrieve is open to any active workspace member.

**Constraint**: `UniqueConstraint(workspace, name, condition=Q(deleted_at__isnull=True))`.

`FileAsset.EntityTypeContext` gets a new value `EXPORT_TEMPLATE_LOGO`.

### 1.5 `WorkspaceFeatureFlag` (new): rollout (FR-080/081)

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` (CASCADE) | |
| `key` | `CharField(64)` choices from `plane.utils.feature_flags.FeatureFlag` | `FEATURE_COEDIT`, `FEATURE_COEDIT_PRESENCE`, `FEATURE_COEDIT_OFFLINE`, `FEATURE_COEDIT_EMBEDS`, `FEATURE_COEDIT_VERSIONS`, `FEATURE_COEDIT_EXPORT_TEMPLATES`, `FEATURE_COEDIT_CATCHUP` |
| `is_enabled` | `BooleanField`, default False | |

**Constraint**: `UniqueConstraint(workspace, key, condition=deleted_at null)`.

**Effective value**: `env COEDIT_ENABLED` AND `FEATURE_COEDIT` AND (sub-flag, or `True` for the base flag). Results are cached in Redis for 30 s, and the cache is invalidated on save.

### 1.6 `CoeditAuditEvent` (new): spec entity "Audit event" (FR-007)

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` (CASCADE) | |
| `actor` | FK → `User` (SET_NULL, null) | |
| `event_type` | `CharField(48)` choices | see below |
| `page_id` | `UUIDField`, null | not an FK, so the record survives a page hard-delete |
| `entity_type` / `entity_id` | `CharField(32)` / `UUIDField`, null | e.g. template, version |
| `metadata` | `JSONField`, default `{}` | reason codes, limits, durations; never page content |
| `ip_address` | `GenericIPAddressField`, null | |
| `user_agent` | `TextField`, blank | |
| `source` | `CharField(8)` `api` / `live` | |

**Event types**:
- `session_denied`, `session_downgraded`, `session_closed_revoked`
- `change_rejected_readonly`, `change_rejected_malformed`, `rate_limited`
- `offline_resync_rejected`
- `version_restored`
- `export_started`, `export_completed`, `export_failed`
- `template_created`, `template_updated`, `template_deleted`
- `catchup_denied`

**Index**: `(workspace, created_at)`, `(page_id, created_at)`.

The **Export job** entity is represented by the `export_*` events. Their `metadata` holds `{job_id, template_id, status, duration_ms, output_bytes, images_fetched, images_refused, limit_hit}` (R§9).

### 1.7 Unchanged but relied on

- `Page`: `access`, `owned_by`, `archived_at`, `deleted_at`, `is_locked`, `description_binary` (latest snapshot), `projects` via `ProjectPage`.
- `ProjectMember`, `WorkspaceMember`, `User.is_active`: sources of revocation signals (R§1).
- `Issue` (work item): embed source. Its read access comes from the existing project-member/guest rules.
- `DeployBoard`: decides whether a page counts as "published" in the public embed/export mode (R§12).

---

## 2. Ephemeral server state (apps/live: memory and Redis)

### 2.1 Live session: `CoeditSession` (memory, per Hocuspocus `Connection`)

Stored in `HocusPocusServerContext` (extended in `apps/live/src/types/index.ts`):

| Field | Type | Notes |
|-------|------|-------|
| `userId` | string | from `onAuthenticate` (existing) |
| `displayName`, `avatarUrl` | string | from `/api/users/me/`. **No email** |
| `color` | string | `palette[hash(userId) % n]` |
| `access` | `"read" \| "edit"` | mirrors `connection.readOnly` |
| `lastValidatedAt` | epoch ms | |
| `serverName` | string | `HocusPocusServerManager.serverName` |
| `coeditFeatures` | string[] | from live-access |
| `buckets` | token buckets (doc, bytes, awareness) | R§2 |
| `ownedAwarenessIds` | Set<number> | clientIDs bound to this connection (R§6) |
| `embedWatches` | Set<`type:id`> | R§8 |

**Access transitions**:

```text
           connect+auth ok          revalidate: read_only=true
 (none) ───────────────▶ edit ─────────────────────────────▶ read
                          ▲  ◀──────revalidate: read_only=false──┘
                          │
   revalidate 404/401, user inactive, page deleted ──▶ closed (4005, audited)
   malformed/oversize ──▶ closed (4006, audited)    rate-limit sustained ──▶ closed (4007, audited)
```

### 2.2 Presence state (memory only, FR-034)

- **Awareness** (Yjs): `{v:1, cursor?: RelPos, selection?: {anchor: RelPos, head: RelPos}, section?: string(≤64)}`. Max 4 KiB. Any other key is rejected.
- **Roster** (`Map<awarenessClientId, RosterEntry>` per document): `RosterEntry = {userId, displayName, avatarUrl, color, serverName, lastActiveAt}`.
  - An entry is removed on disconnect, after 30 s of awareness timeout, or after 15 min of inactivity.
  - It is never written to Redis keys or the DB. Only pub/sub deltas cross nodes.

### 2.3 Redis keys

| Key | Type | TTL / retention | Purpose |
|-----|------|-----------------|---------|
| `coedit:page:{id}:seq` | string (INCR) | none (seeded from `PageDocumentState.version`) | server version allocator |
| `coedit:page:{id}:wal` | stream `{seq, actor_id, ts, origin, update}` | trimmed after Django ack | write-ahead log (R§3) |
| `coedit:page:{id}:snapshot-lock` | Redlock | 30 s | single snapshotter |
| `coedit:changed:{page\|work_item}:{id}` | pub/sub channel | n/a | embed freshness (R§8) |
| `coedit:ff:{workspace_id}` | hash | 30 s | feature flag cache (Django-owned) |
| `hocuspocus:admin` (existing) | pub/sub | n/a | new `revalidate` command |

---

## 3. Device state (browser IndexedDB): spec entity "Offline queue"

Owned by `packages/editor/src/core/coedit/offline/`.

| Store | Name | Contents |
|-------|------|----------|
| Yjs doc cache | `plane-coedit:{userId}:{pageId}` (y-indexeddb) | full local Y.Doc, including unsynced updates |
| Meta | `plane-coedit-meta:{userId}`, object store `pages`, key `pageId` | `{pageId, workspaceSlug, projectId, pendingCount, firstPendingAt, lastSyncedAt, lastServerVersion, state, rejectReason?}` |

**Sync state transitions** (FR-025):

```text
synced ──local edit (offline or unacked)──▶ pending(n)
pending ──server SyncStatus, unsyncedChanges=0──▶ synced
pending ──reconnect: read-only / 404 / archived──▶ rejected(reason)   [local data kept; copy-out offered]
pending ──firstPendingAt > 30 days at reconnect──▶ stale ──user Merge──▶ pending (connect)
                                                       └─user Discard─▶ (DB deleted) synced
any ──sign-out (after warning)──▶ purged (all DBs for userId deleted)
any ──QuotaExceededError──▶ (banner) storage-full; further offline edits not persisted
```

---

## 4. Embed reference (document content)

Tiptap node `coeditEmbed`:
- **Attributes**:
  - `entityType` is `"page" | "work_item"`;
  - `entityId` is a UUID;
  - `sectionId` is an optional string of up to 64 chars from `[A-Za-z0-9_-]`.
- **Serialized HTML**: `<coedit-embed entity-type="page" entity-id="…" section-id="…"></coedit-embed>`, always empty.
- **Placement**: a block-level atom with no editable content inside.
- **Validation on the server**: the resolver re-validates the attributes. Invalid attributes resolve to `no_access`.

**Resolution result** (per viewer, never persisted):

| `status` | Meaning | Reveals |
|----------|---------|---------|
| `ok` | viewer can read | `title`, `html` (section or full), `updated_at`, `url` |
| `no_access` | forbidden, nonexistent, other workspace, unpublished in public mode | nothing |
| `unavailable` | soft-deleted **and** viewer could read it | nothing beyond "unavailable" |
| `cycle` | entity already in render path | nothing |
| `depth_limit` | depth ≥ 3 | `url` only if viewer can read |
| `over_limit` | >50 embeds in render | `url` only if viewer can read |

---

## 5. Requirement → entity traceability

| FR | Entities |
|----|----------|
| FR-001–004 | Live session, `PageLiveAccess` (capabilities adapter), revalidate command |
| FR-006 | `PageUpdate.actor` |
| FR-007 | `CoeditAuditEvent` |
| FR-010–014 | Live session buckets, Redis WAL, `PageUpdate`, `PageDocumentState` |
| FR-020–026 | IndexedDB doc + meta |
| FR-030–035 | Awareness + roster (memory) |
| FR-040–045 | `PageVersion` (extended) |
| FR-050–057 | `coeditEmbed` node, resolution result, `coedit:changed:*` |
| FR-060–067 | `ExportTemplate`, `CoeditAuditEvent` (export job) |
| FR-070–074 | `PageUpdate`, `PageDocumentState` |
| FR-080–081 | `WorkspaceFeatureFlag` |
