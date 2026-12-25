# Data Model: Live Co-edit

**Feature**: `001-live-coedit` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Each is marked **existing** (already in the repo, changed here), **new** (added here), or **transient** (kept in memory or Redis, never in Postgres). Django models live in `apps/api/plane/db/models/`; the new ones are added to `apps/api/plane/db/models/page.py` or a sibling module and exported from `apps/api/plane/db/models/__init__.py`.

## Page (existing)

Source: `apps/api/plane/db/models/page.py` (`Page`, table `pages`).

- Fields used by this feature: `id`, `workspace`, `name`, `description_binary` (Yjs state, the source of truth for merge), `description_json`, `description_html`, `description_stripped`, `owned_by`, `access` (0 public, 1 private), `archived_at`, `is_locked`, `deleted_at`.
- No schema change. Live editing writes `description_binary` through the live server's persistence extension (`apps/live/src/extensions/database.ts`).
- Access is decided by `ProjectPage` links plus project membership, as in `ProjectPagePermission` (see the Grants row in `research.md`, "Repository findings"). Not a new role.

## PageVersion (existing, changed)

Source: `apps/api/plane/db/models/page.py` (`PageVersion`), written by `apps/api/plane/bgtasks/page_version_task.py`.

Fields: `page`, `workspace`, `owned_by` (the member responsible), `description_json`, `description_html`, `description_binary`, `description_stripped`, `sub_pages_data`, `last_saved_at`.

Changes:

| Change | Rule | Source requirement |
|--------|------|--------------------|
| Retention | Kept for at least 1 year, or the workspace retention setting. Deleted with the page. | FR-026 |
| Count limit | The 20-version cap in `cleanup_task.py` is removed for live-coedit pages. | FR-026 |
| Recording | Snapshot every 5 minutes of active editing, and at the end of a 60-second idle period. Throttled per page, not per user. | FR-022 |
| Restore | Restoring first records the replaced content as a new version, then applies the restored content as a CRDT change. The version used for restore is never mutated. | FR-024, FR-025 |
| Immutability | Versions are never edited. | Key Entities |

Validation rules:
- `description_binary` must be present for a live-coedit page version.
- `owned_by` is the member who caused the snapshot (or who requested the restore).

State transitions: none. A version is created and then read, restored from, or removed by retention.

## PageUpdateLog (new)

Purpose: ordered record of committed Yjs updates, used for catch-up (US7). Table `page_update_logs`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key, from `BaseModel`. |
| `workspace` | FK `Workspace` | Cascade. |
| `page` | FK `Page` | Cascade on permanent delete (FR-026). |
| `seq` | bigint | Monotonically increasing per page, assigned by the writer under a row lock on the page. |
| `update` | binary | One Yjs update, as committed. |
| `actor` | FK `User`, nullable | Member whose session produced the update. Null for server-side restores. |
| `created_at` | timestamp | |

Constraints: unique `(page, seq)`. Index on `(page, seq)` for range reads.

Validation rules:
- `seq` for a page never goes backward.
- Rows are retained with the page versions (1 year). A catch-up request older than the earliest retained `seq` gets "fetch full page" (FR-034).

Relationships: `Page` has many `PageUpdateLog`; `PageVersion` is independent (versions are snapshots, the log is updates).

## EmbedBlock (new, editor node, no table)

Lives inside the page's rich-text content (`description_json`), not in its own table. Node name `page-embed` (for pages) or the existing `work-item-embed` (for work items).

| Attribute | Type | Notes |
|-----------|------|-------|
| `source_type` | `"page"` or `"work_item"` | |
| `source_id` | UUID | Reference only. |

The block holds no content. The resolved content is returned by the resolver for each viewer and is never written back into the page (FR-018).

Resolution result (returned by `POST /api/workspaces/{slug}/embeds/resolve/`, not stored):

- `status`: `"ok"`, `"restricted"`, `"unavailable"`, `"cycle"`, `"depth_exceeded"`.
- `content`: present only when `status` is `"ok"`. Nested embeds appear as their own results.
- `depth`: 0 to 3.

Validation rules:
- Nesting depth at most 3 below the containing page (FR-019).
- `visited` set per resolution prevents cycles (FR-020).
- A source that is deleted or archived resolves to `unavailable` (FR-021).

## ActivityEvent (transient, Redis)

Key `liveco:activity:{page_id}`, a Redis list, newest first.

| Field | Notes |
|-------|-------|
| `type` | `join`, `leave`, `presence`. |
| `user` | `{ display_name, avatar }` only. Never email. |
| `section` | Optional section label. |
| `at` | Epoch milliseconds. |

Limits: at most 200 entries (`LTRIM`), and the key expires 30 minutes after the last write (`EXPIRE`). Covers FR-016 without a table.

## EditSession (transient, live server memory)

One Hocuspocus connection to a page.

| Field | Notes |
|-------|-------|
| `user_id`, `workspace_slug`, `page_id` | From the authenticated context. |
| `project_id` | From the access response. |
| `access` | `edit` or `view` (read-only), set at connection time. |
| `last_access_check_at` | Updated by the 4-minute re-check timer. The session is closed when it is older than 5 minutes without a successful check (FR-010). |

State transitions:

```text
connecting --(auth ok, edit)--> editing
connecting --(auth ok, view or guest)--> viewing
editing --(re-check: read_only)--> viewing        [notify: downgraded]
editing|viewing --(re-check: 404)--> closed        [notify: removed]
editing|viewing --(no successful check for 5 min)--> closed   [notify: access unknown]
any --(page deleted)--> closed                      [notify: page_unavailable]
```

## Presence (transient, awareness)

Yjs awareness state per connection: `user.name`, `user.avatar` (set by the server), `section`, `cursor` and `selection` (client-supplied, relative positions). Email is never in the awareness state.

## OfflineChangeBatch (client-side, IndexedDB)

Held by `y-indexeddb` in the browser. Not a server entity.

| Field | Notes |
|-------|-------|
| `page_id` | |
| `pending` | Derived from the local state vector being ahead of the server-acknowledged vector. |
| `status` | `waiting`, `syncing`, `synced`, or `blocked_by_access`. |

Rules: a batch is cleared only after the server acknowledges it. A `blocked_by_access` batch is kept on the device and shown to the user (FR-014).

## ExportTemplate (new)

Table `export_templates`, one row per workspace.

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK, unique | One template per workspace (FR-029). |
| `version` | integer | Incremented on every accepted upload. |
| `definition` | JSON | Declarative layout: `header`, `footer`, `cover`, `section_styles`. |
| `uploaded_by` | FK `User` | |
| `created_at`, `updated_at` | timestamps | From `BaseModel`. |

Validation rules (FR-030, FR-031):
- Only allowed element types and computed fields: `page_title`, `export_date`, `author`.
- Size and count limits on elements, and no fields outside the allowlist.
- Rejected uploads return a message naming the offending field; nothing is saved.

State transitions: `vN` is current. An export that starts records `vN` in its job and keeps using it even if `vN+1` is uploaded (FR-032).

## ExportJob (new)

Table `export_jobs`, one row per export request, kept for audit and the report.

| Field | Type | Notes |
|-------|------|-------|
| `page` | FK `Page` | |
| `requested_by` | FK `User` | |
| `template_version` | integer, nullable | The `ExportTemplate.version` used, or null when no template is set. |
| `status` | enum | `running`, `succeeded`, `failed`, `timed_out`. |
| `missing_images` | JSON list | Asset IDs that could not be fetched (FR-028). |
| `started_at`, `finished_at` | timestamps | Used for the 60-second limit (FR-031). |

State transitions: `running` → `succeeded` | `failed` | `timed_out`. No transition goes back to `running`.

## WorkspaceFeatureFlag (new)

Table `workspace_feature_flags`.

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK | |
| `feature` | string | `live_coedit` for this feature. |
| `enabled` | boolean | |

Unique `(workspace, feature)`. The feature is active only when the environment flag `LIVE_COEDIT_ENABLED` is also set (research R2).

## Relationships summary

- `Workspace` 1—* `Page`, `ExportTemplate` (0 or 1), `WorkspaceFeatureFlag`.
- `Page` 1—* `PageVersion`, `PageUpdateLog`, `ExportJob`.
- `Page` *—* `Project` through `ProjectPage` (existing).
- `EmbedBlock` references `Page` or work item; no foreign key, resolved at read time.
