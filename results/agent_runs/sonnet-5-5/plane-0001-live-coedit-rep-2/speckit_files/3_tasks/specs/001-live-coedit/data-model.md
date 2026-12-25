# Data Model: Live Co-edit

All new tables inherit `BaseModel` (UUID pk, audit fields, soft delete) and are workspace-scoped (FR-036). Migrations are generated with `makemigrations`; `migrations_lockfile.txt` is updated by the command.

## Existing: Page (`db.Page`)
Unchanged columns. `description_binary` (Yjs state) remains the source of truth; `description_html/json` are derived on store. Embeds appear in these only as reference nodes (FR-018).

## Changed: PageVersion (`db.PageVersion`)
| Field | Type | Notes |
|---|---|---|
| kind | CharField choices `auto, idle, pre_restore, restore, manual` default `auto` | FR-019/021 |
| contributors | ManyToMany(User) via JSON-free through table `PageVersionContributor` | server-set from verified connections (FR-004) |
| restored_from | FK(PageVersion, null, SET_NULL) | set on `restore` kind |
| restored_by | derived from `owned_by` for `restore` kind | records who (FR-021) |
| seq | BigInteger, null | `PageUpdate.seq` the snapshot covers; used for catch-up compaction |
Rules: `description_*` never holds resolved embed content. Pruning removes only versions older than 90 d **and** beyond the newest 100 (FR-022). The 600 s same-owner merge in `track_page_version` is skipped for flag-on pages.

## New: PageUpdate (`db.PageUpdate`)
| Field | Type | Notes |
|---|---|---|
| page | FK(Page) | indexed with seq |
| workspace | FK(Workspace) | |
| seq | BigInteger | strictly increasing per page; unique `(page, seq)` |
| update | BinaryField | Yjs update, ≤ MAX_UPDATE_BYTES |
| author | FK(User, null) | set by server from connection identity (never client) |
| created_at | DateTime | from BaseModel |
Rules: append-only; compacted into the newest snapshot beyond the compaction horizon; rows deleted with page.

## New: ExportTemplate (`db.ExportTemplate`)
| Field | Type | Notes |
|---|---|---|
| workspace | FK(Workspace) | |
| name | CharField(255) | unique per workspace (partial, non-deleted) |
| definition | JSONField | validated against `contracts/export-template.schema.json`; ≤16 KiB |
| is_approved | Boolean default False | exporters can pick only approved |
| created_by / updated_by | via BaseModel | admin-only writes (FR-027) |
State: `draft(is_approved=false) → approved → draft` (admin toggles). Save is rejected (400) if schema validation fails.

## Non-persistent / client / cache entities
- **Presence state** (awareness, Redis list TTL 300 s): `{name, avatar, color, cursor, selection, section}`; no email/id. Guests: count only.
- **Capability**: `edit | read | none`, returned by `evaluate_page_capability`; cached on a connection ≤30 s.
- **Embed reference** (inside Yjs doc): `pageEmbed{pageId, blockId?}`, `workItemEmbed{workItemId}`; resolved result `{status, ...}` is transient.
- **Offline queue**: client IndexedDB Yjs doc + metadata `{offlineSince, lastSyncedSeq}`.
- **Export job**: transient (request id, user, workspace, limits); concurrency tracked by a Redis counter `export:ws:<id>` with TTL.

## Relationships
Workspace 1—* Page 1—* PageVersion / PageUpdate; Workspace 1—* ExportTemplate; PageVersion *—* User (contributors).

## Settings (deployment config, spec defaults)
`FEATURE_COEDIT=0`, `COEDIT_REVOCATION_INTERVAL_S=30`, `COEDIT_MAX_EDITORS=50`, `COEDIT_MAX_UPDATE_BYTES=1048576`, `COEDIT_MAX_MSGS_PER_SEC=100`, `COEDIT_MAX_PAGE_BYTES`, `COEDIT_MAX_OFFLINE_DAYS=30`, `COEDIT_SNAPSHOT_INTERVAL_S=300`, `COEDIT_RETENTION_DAYS=90`, `COEDIT_RETENTION_VERSIONS=100`, `COEDIT_EMBED_MAX_DEPTH=3`, `COEDIT_PRESENCE_HISTORY_S=300`, `COEDIT_EXPORT_WS_CONCURRENCY=3`.
