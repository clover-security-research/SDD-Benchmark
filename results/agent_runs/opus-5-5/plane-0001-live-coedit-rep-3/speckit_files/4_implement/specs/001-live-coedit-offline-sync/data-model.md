# Phase 1 Data Model: Live Co-edit

**Feature**: `001-live-coedit-offline-sync` | **Date**: 2026-11-27 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This document covers three kinds of entity:
- **Persisted** entities, stored in PostgreSQL through Django models in `apps/api/plane/db/models/`. Every new model extends `BaseModel` (UUID pk, `created_at/updated_at/created_by/updated_by`, soft-delete `deleted_at`).
- **Ephemeral** entities, held in live-server memory.
- **Client-local** entities, held in browser IndexedDB.

Migrations are generated with `uv run python manage.py makemigrations db -n <name>`, one per rollout phase, and committed together with `apps/api/migrations_lockfile.txt`.

---

## 1. Persisted (PostgreSQL)

### 1.1 `Page` (existing, `db/models/page.py`): changes

| Field | Type | Notes |
|---|---|---|
| `change_seq` | `BigIntegerField(default=0)` | **New.** The server version number for catch-up sync (FR-039). It is incremented under `select_for_update` each time a signed `change_update` is appended. It is never decremented. |

The existing fields `access`, `owned_by`, `is_locked`, `archived_at`, `deleted_at`, `workspace`, and the `projects` relation through `ProjectPage` remain the inputs to "read access" and "edit access" (spec Assumption 9). There is no data migration of `description_binary`: existing content opens unchanged (FR-046).

**Access rules (derived, not stored)**. They mirror `ProjectPagePermission` and `PageLiveAccessEndpoint`:

- **read**: an active `ProjectMember` of a project with an active `ProjectPage` link, in the same workspace slug, and the page is not deleted. In addition, either the user is the owner, or the page is public **and** (the user's role is not GUEST, or `project.guest_view_all_features` is set).
- **edit**: read, **and** (the user is the owner or has role ∈ {ADMIN, MEMBER}), **and** the role is not GUEST unless the user is the owner, **and** `is_locked=False` **and** `archived_at IS NULL`.

### 1.2 `PageVersion` (existing): changes

| Field | Type | Notes |
|---|---|---|
| `kind` | `CharField(max_length=20, choices=[auto, pre_restore], default="auto")` | **New.** Separates scheduled captures from the snapshot taken before a restore (FR-025). |
| `capture_reason` | `CharField(max_length=10, choices=[active, idle, restore], null=True)` | **New.** |
| `content_hash` | `CharField(max_length=64, db_index=True, blank=True)` | **New.** sha256 of `description_binary`. Captures are skipped when the content is unchanged (FR-021). |
| `contributors` | `JSONField(default=list)` | **New.** List of user UUID strings, taken only from signed live store calls or from `request.user` (FR-011, FR-021). |
| `restored_from` | `ForeignKey("self", null=True, on_delete=SET_NULL, related_name="restores")` | **New.** Set on `pre_restore` versions. |
| `owned_by` | existing | For `auto` versions: the last contributor. For `pre_restore`: the restoring actor. |

- **Validation**: `description_json` and `description_binary` hold the page's own document only. Embed nodes keep `{entity_type, entity_id}` attributes and never resolved content (FR-027).
- **Indexes**: `(page_id, -last_saved_at)` and `(page_id, kind)`.
- **Retention** (FR-028) is enforced by the daily task `prune_page_versions`:
  - Keep all versions with `last_saved_at ≥ now-30d`.
  - Keep the newest version per calendar day for `now-365d ≤ last_saved_at < now-30d`.
  - Delete the rest.
  - Both windows are configurable through `PAGE_VERSION_RETENTION_DAYS` and `PAGE_VERSION_DAILY_RETENTION_DAYS`.
- **Concurrency**: captures run in `transaction.atomic()` after `Page.objects.select_for_update().get(pk=…)`, so only one capture runs per page at a time (FR-022).

### 1.3 `PageChange` (new): catch-up change log

| Field | Type | Notes |
|---|---|---|
| `page` | `ForeignKey(Page, CASCADE, related_name="changes")` | |
| `workspace` | `ForeignKey(Workspace, CASCADE)` | Used for scoping and pruning. |
| `seq` | `BigIntegerField` | Copied from `Page.change_seq` after the increment. |
| `update` | `BinaryField` | A Yjs update, the diff since the previous live store. Only the page's own content (FR-042). |
| `byte_size` | `IntegerField` | Used for response pagination budgeting. |

- **Constraints**: `UniqueConstraint(page, seq)`, and an index on `(page, seq)`.
- **Validation**: rows are created only when the description PATCH carries a valid `X-Plane-Live-Signature`. Each update is limited to `LIVE_MAX_MESSAGE_BYTES`.
- **Retention**: rows older than 30 days are deleted by the same daily task. `min(seq)` of the remaining rows defines the reload threshold (FR-041).
- `db_table = "page_changes"`.

### 1.4 `PageActivity` (new): user-visible page activity

| Field | Type | Notes |
|---|---|---|
| `page` | `ForeignKey(Page, CASCADE, related_name="activities")` | |
| `workspace` | `ForeignKey(Workspace, CASCADE)` | |
| `project` | `ForeignKey(Project, CASCADE, null=True)` | The project in which the action was taken. |
| `actor` | `ForeignKey(User, SET_NULL, null=True)` | |
| `verb` | `CharField(max_length=40)` | v1: `restored`. |
| `metadata` | `JSONField(default=dict)` | For `restored`: `{source_version_id, pre_restore_version_id}`. Never contains content. |
| `epoch` | `FloatField` | Same convention as `IssueActivity`. |

- `db_table = "page_activities"`, ordered by `-created_at`.
- Visible to anyone with current read access to the page (FR-026).

### 1.5 `PageExportTemplate` (new)

| Field | Type | Notes |
|---|---|---|
| `workspace` | `ForeignKey(Workspace, CASCADE, related_name="page_export_templates")` | |
| `name` | `CharField(max_length=255)` | Unique per workspace among non-deleted rows. |
| `definition` | `JSONField` | Must validate against [`contracts/export-template.schema.json`](./contracts/export-template.schema.json). Serialized size ≤ 1 MiB (FR-036). |
| `is_default` | `BooleanField(default=False)` | At most one default per workspace (partial unique constraint). |
| `schema_version` | `PositiveSmallIntegerField(default=1)` | |

- **Permissions**: create, update and delete require an active workspace ADMIN. List and retrieve are open to any active workspace member.
- Every change emits a `PageActivity`-equivalent audit **log** line `export.template_changed`, which records the actor, template id and action but no content.

### 1.6 Existing models touched (read-only use)

- `ProjectMember`, `WorkspaceMember`, `User.is_active`, sessions: the inputs to access, and the sources of access-change events (§3.1).
- `DeployBoard(entity_name="page")`: a published page and its anchor (FR-018, FR-033, FR-038).
- `FileAsset(page=…)`: workspace images used in export (FR-035).

---

## 2. Ephemeral (live server memory, per node)

### 2.1 `CoeditConnectionContext`

This extends `HocusPocusServerContext` in `apps/live/src/types/index.ts`.

| Field | Type | Notes |
|---|---|---|
| `userId` | `string` | From the `/users/me` check, not from the token alone (FR-011). |
| `profile` | `{ id, display_name, avatar_url }` | Server-owned presence identity (FR-016). There is no email. |
| `audience` | `"member" \| "guest"` | |
| `workspaceSlug`, `projectId` | `string` | `projectId` always comes from `live-access`, never from the socket. |
| `access` | `AccessState` | See below. |
| `rate` | sliding-window counters | FR-008. |
| `contributedSinceStore` | `boolean` | Set when an accepted update arrives. Feeds `contributors`. |

**`AccessState` state machine** (FR-004, FR-005):

```text
            ┌──────── revalidate ok (read_only=false) ────────┐
            ▼                                                  │
 [edit] ──revalidate read_only=true / event──► [read] ─────────┘
   │                                             │
   │ 404 / user mismatch / 401                   │ 404 / 401
   ▼                                             ▼
 [revoked] ◄───────────── 2 consecutive transport failures from [edit] go to [read] (fail-closed)
   │
   └─► connection closed (4004 ACCESS_REVOKED | 4005 SESSION_EXPIRED); terminal
```

- Fields: `level: "edit" | "read" | "revoked"`, `validatedAt: number`, `consecutiveFailures: number`, `inFlight?: Promise`.
- **Invariant**: `connection.readOnly === (level !== "edit")`.
- **Invariant**: when `now - validatedAt > 30s`, writes are rejected until a check succeeds.

### 2.2 `PresenceEntry` (awareness state, sanitized)

| Field | Source | Notes |
|---|---|---|
| `user.id`, `user.name`, `user.avatar`, `user.color` | server (`profile`, `color = palette[hash(userId) % n]`) | Client values are overwritten. |
| `cursor` | client | Y relative positions `{anchor, head}`. Passed through as opaque data, with size limits. |
| `section` | client | A string of at most 200 chars (heading id/text). |

- Other keys are dropped. The total encoded size per message is ≤ 16 KiB.
- A clientID is bound to its first connection.
- Guests never receive these entries and never contribute them (FR-018).

### 2.3 `RecentActivityEntry`

The data is `{userId, name, avatar, color, leftAt}` in a per-document `Map`, keyed by userId. It expires 10 min after `leftAt`, held only in memory, and is propagated to other nodes through stateless Redis broadcasts (FR-019).

### 2.4 `ExportJob`

The job record is `{requestId, userId | anchor, pageId, templateId?, status: queued|rendering|done|failed, startedAt, limits:{maxPages:200, maxImages:100, timeoutMs:60000}, imagesFetched, bytesFetched}`. It lives in the worker-pool queue of the node handling the request and is not persisted. Failure codes are `EXPORT_TIMEOUT`, `EXPORT_LIMIT_EXCEEDED`, `EXPORT_QUEUE_FULL`, `EXPORT_TEMPLATE_INVALID` (fallback), and `NOT_FOUND`.

---

## 3. Messages and events (not persisted)

### 3.1 `AccessChangeEvent` (Redis channel `plane:live:access`)

The event is published by the API with `transaction.on_commit`. Its full schema is in [`contracts/access-events.md`](./contracts/access-events.md). An event never grants access. It only triggers an immediate re-validation of the connections it matches.

### 3.2 Live stateless messages

Defined in [`contracts/live-websocket-protocol.md`](./contracts/live-websocket-protocol.md).

---

## 4. Client-local (browser IndexedDB)

| Store | Key | Content | Lifecycle |
|---|---|---|---|
| `y-indexeddb` database per page (existing) | `docId` = page id | Yjs updates of the local doc, which form the offline queue (FR-009) | Survives restarts. Cleared only after quarantine (below) or page deletion confirmation. |
| `plane-coedit-quarantine` (new) | `[pageId, createdAt]` | `{pageId, workspaceSlug, reason: "access_lost" \| "page_deleted" \| "too_large", update: Uint8Array, html: string, createdAt}` | Kept until the user dismisses it after copy/download (FR-013). Never replayed automatically. |

The `SyncStatus` value (`synced | syncing | offline_unsynced | sync_failed`) is derived state in the `packages/editor` sync status manager. It is surfaced through the page store `apps/web/store/pages/base-page.ts` (`syncStatus` observable) and is not persisted.

---

## 5. Entity relationships

```text
Workspace 1─* Page *─* Project (via ProjectPage)
Page 1─* PageVersion (restored_from → PageVersion)
Page 1─* PageChange (seq ordered)
Page 1─* PageActivity
Workspace 1─* PageExportTemplate
Page 1─* DeployBoard(entity_name="page")   (publish/anchor)
Page ──(embed reference in content, attrs only)──► Page | Issue  (same workspace only)
```
