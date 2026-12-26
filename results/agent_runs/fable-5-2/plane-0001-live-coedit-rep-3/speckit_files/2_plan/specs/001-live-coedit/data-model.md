# Data Model: Live Co-edit

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Three stores are involved: PostgreSQL through Django models (`apps/api/plane/db/models`), Redis for short-lived collaboration state (owned by `apps/live`), and IndexedDB on the device (owned by `packages/editor`). Django models extend `BaseModel` (uuid `id`, `created_at`, `updated_at`, `created_by`, `updated_by`, soft-delete `deleted_at`) unless noted. Migrations are generated with `makemigrations`, which also rewrites `apps/api/migrations_lockfile.txt`.

## Entity map

| Spec entity | Where it lives |
|-------------|----------------|
| Page | `Page` (existing, unchanged schema) |
| Participant session | In-memory Hocuspocus connection context (`apps/live`), not persisted |
| Change | Yjs update; transiently in the Redis write-ahead log, durably merged into `Page.description_binary` |
| Pending change queue | IndexedDB on the device |
| Presence state | Yjs awareness (in memory) + Redis roster and 5-minute history |
| Embed block | Node in the page document + `PageEmbed` registry row |
| Page version | `PageVersion` (existing, extended) |
| Export template | `PageExportTemplate` (new) |
| Sync point | Opaque token computed per request, not stored |
| Access grant | Computed by `resolve_page_access` from existing membership/page data (Grants stand-in), not stored |

## PostgreSQL (Django)

### Page (existing — no schema change)

Authoritative current content: `description_binary` (Yjs state), with derived `description_html`, `description_json`, `description_stripped`. Relevant existing fields: `owned_by`, `access` (0 public / 1 private), `is_locked`, `archived_at`, `workspace`, `projects` through `ProjectPage`.

Rules used by this feature:

- Written only by the internal store endpoint when the feature is on; the store is refused for a deleted or archived page, and open sessions are then told the page is unavailable.
- Content size limit as enforced today (HTTP 413 → sessions are told and closed).

### PageCollaborationSetting (new, table `page_collaboration_settings`)

One row per workspace; absence means "off".

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | OneToOne → `Workspace`, cascade | unique |
| `is_enabled` | boolean, default `False` | whole-feature switch for the workspace (FR-009) |
| `released_phase` | small int 0–7, default `0` | highest phase released: 1 multi-writer, 2 presence, 3 offline, 4 embeds, 5 versions, 6 export, 7 catch-up |
| `export_templates_enabled` | boolean, default `False` | stand-in for the enterprise entitlement (FR-038) |
| `version_interval_seconds` | positive int, default `600` | FR-028; minimum 60 |

Derived, not stored — `capabilities(workspace)`: empty when the instance switch `LIVE_COEDIT_ENABLED` is off or `is_enabled` is false; otherwise the phase names up to `released_phase`, plus `export_templates` when both `export` is released and `export_templates_enabled` is true.

Validation: `released_phase` within 0–7; only workspace admins may change the row.

### PageVersion (existing, extended — table `page_versions`)

Existing fields kept: `workspace`, `page`, `last_saved_at`, `owned_by`, `description_binary`, `description_html`, `description_stripped`, `description_json`, `sub_pages_data`.

| New field | Type | Notes |
|-----------|------|-------|
| `kind` | char(16), choices `auto_interval`, `auto_idle`, `pre_restore`, `restore`, `legacy`; default `legacy` | why the version exists |
| `embeds_data` | JSON, default `{}` | embeds as resolved when the version was saved (FR-027); same shape as the `embeds_resolved` message |
| `contributors` | JSON list of user ids, default `[]` | people whose changes are in this version |
| `restored_from` | FK → `PageVersion`, null, `SET_NULL` | set when `kind = restore` (FR-033) |
| `restored_by` | FK → `User`, null, `SET_NULL` | who restored (FR-033); "when" is `last_saved_at` |
| `save_key` | char(96), null | idempotency key: page id + hash of the saved state vector |

Constraints and rules:

- Unique (`page`, `save_key`) where `save_key` is not null and `deleted_at` is null (FR-034: a repeated save cannot create a second version).
- `kind = restore` requires `restored_from` and `restored_by`; other kinds require both null.
- `owned_by` is the first contributor, or the restorer for `restore` / `pre_restore`.
- Versions are never updated after creation and never pruned while the feature is on. The legacy task (merge + prune at 20) applies only to workspaces with the feature off.
- Index (`page`, `-last_saved_at`) for listing.

State transitions for a page's history:

```text
editing ──(interval elapsed & changed)──▶ auto_interval version
editing ──(idle / unload & changed)─────▶ auto_idle version
restore requested ──▶ pre_restore version (current content)
                  ──▶ content replaced as a forward change
                  ──▶ restore version (restored_from, restored_by)
```

### PageEmbed (new, table `page_embeds`)

Registry of embeds that the server is allowed to resolve (research R7).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` | containing page and source must both belong to it |
| `page` | FK → `Page`, cascade | containing page |
| `source_type` | char(16), choices `page`, `issue` | |
| `source_identifier` | UUID | id of the source page or issue |
| `block_id` | char(64) | the embed node's `id` attribute in the document |
| `created_by` (BaseModel) | FK → `User` | the person whose access to the source was checked |

Constraints and rules:

- Unique (`page`, `source_type`, `source_identifier`, `block_id`) where `deleted_at` is null.
- `source_identifier != page_id` when `source_type = page` (a page cannot embed itself; longer loops are handled at resolution time).
- Created only when the caller has edit access to `page` and view access to the source, both in `workspace`.
- Index (`source_type`, `source_identifier`) — reverse lookup "which pages embed this source" for live refresh.
- A row whose source is deleted or archived stays; resolution returns `unavailable` (FR-026).
- Rows are soft-deleted when the block is removed from the page (reconciled on store from the node ids present in the document).

### PageExportTemplate (new, table `page_export_templates`)

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace`, cascade | owner |
| `name` | char(255) | unique per workspace among non-deleted rows |
| `definition` | JSON | must validate against [contracts/export-template.md](./contracts/export-template.md); serialized size ≤ 32 KB |
| `schema_version` | small int, default `1` | version of the template schema the definition was validated against |
| `is_default` | boolean, default `False` | at most one default per workspace |

Rules: create/update/delete by workspace admins only, and only when the `export_templates` capability is on; the definition is validated on save and again when used; a logo reference must be an asset id belonging to the same workspace.

## Redis (owned by `apps/live`)

| Key | Type | Content | Lifetime |
|-----|------|---------|----------|
| `live:wal:<page_id>` | stream | accepted Yjs updates (binary) with the contributing user id | trimmed after each successful store; replayed on load |
| `live:presence:<page_id>` | stream | `join` / `leave` / `section` events: user id, display name, client id, section, timestamp | entries older than 5 minutes trimmed on every write; key TTL 300 s (FR-013) |
| `live:roster:<page_id>` | hash | awareness client id → identity (`id`, `display_name`, `avatar_url`, `email`, `access`, `is_guest`) | field removed on disconnect; key TTL refreshed while anyone is connected |
| `live:version:<page_id>` | string | timestamp and state-vector hash of the last version cut | 24 h TTL; rebuilt from the API when missing |
| `live:embedders:<source_type>:<source_id>` | set | ids of currently loaded pages that embed the source | removed on unload |
| existing Hocuspocus keys | — | pub/sub fan-out and store lock | unchanged |

## In-memory (per connection, `apps/live`)

**Participant session** — the Hocuspocus connection context, extended from today's `HocusPocusServerContext`:

| Field | Notes |
|-------|-------|
| `userId`, `displayName`, `avatarUrl`, `email` | from the access decision; for guests `userId` is null and `isGuest` is true |
| `documentType` | `project_page` or `published_page` |
| `workspaceSlug`, `projectId` | project comes from the checked page, never from the client |
| `access` | `edit` or `view`; fixed for the life of the connection (FR-004); mirrored in `connection.readOnly` |
| `capabilities` | list from the access decision |
| `decidedAt` | when access was decided |

Lifecycle: `connecting → authenticated(edit | view) → closed`. A refused decision never reaches `authenticated` and receives no content or presence (FR-006). There is no transition between `edit` and `view` inside one connection.

## On the device (IndexedDB, `packages/editor`)

| Store | Key | Content |
|-------|-----|---------|
| Document cache (y-indexeddb) | `plane-page:<user_id>:<page_id>` | Yjs updates for the page, including unsynced ones |
| Meta (y-indexeddb custom store) | `pending` | `true` while local changes are unacknowledged (FR-015) |
| Meta | `rejected` | set with reason and time when a reconnect did not grant edit access while changes were pending (FR-020) |

Rules: caches for a user are removed on sign-out; a cache with `pending` or `rejected` set is never removed automatically.

Client sync state (derived, shown in the UI): `synced → pending (offline or unacknowledged) → syncing → synced`, or `pending → rejected` when access was removed.

## Sync point (computed, not stored)

`base64url( format-version byte ‖ Yjs state vector )`, at most 64 KB. It describes what the client already holds, so the server needs no per-client record. An absent, undecodable, oversized or unsupported-version token means "send the full page" (FR-044); so does the case where the incremental update would be no smaller than the full state.
