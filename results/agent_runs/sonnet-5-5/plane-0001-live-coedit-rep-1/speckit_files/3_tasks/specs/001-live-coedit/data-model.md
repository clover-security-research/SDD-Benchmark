# Data Model: Live Co-edit

All Django models live in `apps/api/plane/db/models/page.py` (new migration generated with
`makemigrations db -n live_coedit`, lockfile committed). All extend `BaseModel` (soft delete, audit fields).
Ephemeral entities (presence, connection) are never persisted.

## Existing, extended

### PageVersion (extend)
| Field | Type | Notes |
|---|---|---|
| `kind` | char(16) | `auto` \| `idle` \| `manual` \| `pre_restore` \| `restore_point` (default `auto`) |
| `server_version` | bigint, null | `PageUpdateLog` position this snapshot covers |
| `contributors` | JSON list of user ids | for "who/when" listing (ids only; names resolved per viewer) |
| `restored_from` | FK PageVersion, null | set on versions created by restore |
Rules: retention deletes `auto`/`idle` older than 90 d except newest 50; `pre_restore`/`restore_point` kept ≥ 90 d.
Embeds are stored as reference nodes only (FR-023).

## New

### PageUpdateLog
| Field | Type | Notes |
|---|---|---|
| `page` | FK Page | indexed |
| `server_version` | bigint | monotonic per page; `UNIQUE(page, server_version)` |
| `update` | binary | one Yjs update, ≤ 1 MiB |
| `author` | FK User | authenticated user of the connection/request |
| `client_update_id` | char(64), null | idempotency key (hash) – `UNIQUE(page, client_update_id)` |
Compaction folds entries older than the retention window into a base state; `compaction_floor` kept on Page (below).

### PageSyncState (1:1 Page)
`page` (1:1), `head_version` (bigint), `compaction_floor` (bigint). Row-locked when allocating versions.

### PageAuditEvent
`workspace`, `page` (nullable), `actor` (FK User, nullable), `action` (`restore`, `access_denied`, `edit_rejected`,
`revoked`, `template_changed`, `export_failed`), `metadata` JSON (version id, reason, counts – no content),
`created_at`. Insert-only; indexed `(workspace, action, created_at)`.

### PageExportTemplate
`workspace` (FK), `name`, `definition` JSON (validated against schema in contracts/http-api.md, ≤ 20 KiB),
`is_default` bool, `created_by`. Unique `(workspace, name)` among non-deleted. Admin-only writes.

### PageExportJob
`workspace`, `page`, `requested_by`, `template` (FK null), `status` (`queued|running|succeeded|failed|expired`),
`error_code`, `result_asset` (FK FileAsset, null; owner-only download), `started_at`, `finished_at`.
State: queued → running → succeeded | failed; succeeded → expired (TTL 24 h).

## Ephemeral / non-persisted

- **Connection context** (live server): `userId`, `workspaceSlug`, `pageId`, `projectId`, `readOnly`,
  `capabilityCheckedAt`, rate bucket.
- **Presence state** (awareness): `{user:{id,name,avatar,color}, cursor, selection}` ≤ 1 KiB; rebuilt server-side.
- **Embed reference** (inside page doc): `{type: "page"|"issue", id}`. Resolved result is never stored.
- **Queued offline change set** (client IndexedDB): Yjs updates + `author`, `createdAt`, `baseServerVersion`.

## Relationships
Page 1—* PageVersion, PageUpdateLog, PageAuditEvent, PageExportJob; Page 1—1 PageSyncState;
Workspace 1—* PageExportTemplate; PageExportJob *—1 PageExportTemplate.
