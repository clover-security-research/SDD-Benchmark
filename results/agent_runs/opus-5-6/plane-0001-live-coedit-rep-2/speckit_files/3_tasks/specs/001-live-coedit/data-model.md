# Data Model: Live Co-edit

Models go in `apps/api/plane/db/models/` and extend `BaseModel` (UUID key, audit columns, soft delete) unless
noted. Migrations are additive and generated with `makemigrations`; the lockfile is committed with them.

## Changed: `PageVersion` (`page_versions`)

| Field | Type | Notes |
|---|---|---|
| `reason` | char(24), default `periodic` | `periodic`, `idle`, `before_restore`, `before_late_merge`, `recovered_edits` |
| `contributors` | JSON list of user UUIDs, default `[]` | From the change log. Empty on old rows; readers fall back to `owned_by` |
| `at_seq` | bigint, null | Log position the version represents |
| `content_hash` | char(64), blank | SHA-256 of canonical `description_json`; prevents unchanged versions |
| `idempotency_key` | UUID, null, unique | Set by the live server |

Index: `(page, last_saved_at desc)`.

**Retention** for pages with a `PageCollabState`: keep all under 7 days; then the last per UTC day up to 90 days;
always keep `before_restore`. Other pages keep the 20-version cap. Rows cascade when the page is hard-deleted.

## New: `PageCollabState` (`page_collab_states`)

One row per page that has been co-edited, created on first load with the flag on. Kept apart from `pages` so
that assigning a sequence never locks or rewrites a row holding megabytes of content.

| Field | Type | Notes |
|---|---|---|
| `page` | one-to-one, cascade | |
| `epoch` | UUID | Replaced when content is written outside the log |
| `head_seq` | bigint, default 0 | Last assigned sequence |
| `snapshot_seq` | bigint, default 0 | Sequence included in `Page.description_*` |
| `oldest_seq` | bigint, default 0 | Entries at or below this have been pruned |
| `last_change_at` | datetime, null | Drives idle versions |

Invariant: `oldest_seq <= snapshot_seq <= head_seq`.

## New: `PageUpdate` (`page_updates`)

Append-only. Plain `models.Model` with a bigint key: no soft delete, because rows are pruned in bulk.

| Field | Type | Notes |
|---|---|---|
| `page` | FK, cascade | |
| `epoch`, `seq` | UUID, bigint | Unique `(page, epoch, seq)` |
| `update` | binary, at most 2 MiB | Yjs update; contains embed references only |
| `actor` | FK user, `SET_NULL` | Verified submitter |
| `kind` | char(16) | `edit`, `restore`, `system` (initial conversion, title migration) |
| `batch_id` | UUID | Unique `(page, batch_id)`; makes append retries idempotent |
| `created_at` | datetime | Server time |

**Append**: lock the state row, return the existing sequence if `batch_id` is known, otherwise increment
`head_seq` and insert. **Prune** (daily): `seq <= snapshot_seq` and older than 7 days, then raise `oldest_seq`.

## New: `WorkspaceCoeditSetting` (`workspace_coedit_settings`)

`workspace` (one-to-one) and `stage` (0 to 7). Effective stage is 0 when `FEATURE_COEDIT` is off or no row exists.

| Stage | Adds |
|---|---|
| 1 | Live editing, leases, change log |
| 2 | Presence |
| 3 | Offline |
| 4 | Embeds |
| 5 | Versions and restore |
| 6 | Export and templates |
| 7 | Catch-up |

## New: `PageExportTemplate` (`page_export_templates`)

`workspace` FK, `name` (at most 120 characters, unique among undeleted rows of the workspace), `layout` JSON (at
most 64 KiB, see [export-template.md](contracts/export-template.md)). Every lookup filters by workspace; a template from elsewhere is
"not found".

## New: `PageAuditEvent` (`page_audit_events`)

Append-only plain model.

| Field | Type | Notes |
|---|---|---|
| `event` | char(32) | `access_denied`, `access_revoked`, `resync_rejected`, `version_restored`, `page_exported`, `template_created`, `template_updated`, `template_deleted` |
| `actor` | FK user, `SET_NULL`, null | |
| `workspace_id`, `page_id` | UUID, null, no FK | Survive deletion; `page_id` may not exist |
| `detail` | JSON | Allowlisted keys only: `reason`, `version_id`, `template_id`, `outcome`, `omitted_images`, `duration_ms`, `audience` |
| `created_at` | datetime | Kept 180 days |

This table is the durable form of the spec's **Export request** entity; the PDF itself is streamed and not stored.

## Not stored in Postgres

### Collaboration session (live server memory)

| Field | Notes |
|---|---|
| `userId`, `displayName`, `avatarUrl`, `email`, `workspaceRole` | From the API, never from the client |
| `sessionKey` | Used only for lease renewal; never logged |
| `mode`, `reason` | `write`, `read`, `none`; reason `role`, `locked`, `archived`, `size_limit` |
| `lastConfirmedAt` | Lease ends 5 minutes later |
| `awarenessClientId` | Bound on first awareness frame |
| `received`, `durable` | Counters behind `coedit.saved` |
| `lateMergePending` | Holds the first mutation until a safety version exists |

```text
connecting ──granted──▶ active(write|read) ◀──lease renewed──┐
    │                        │        └──────────────────────┘
    │ denied/unreachable     ├─ mode changes ─▶ active(other mode)
    ▼                        ├─ access lost ──▶ closed(page_unavailable)
 refused                     ├─ signed out ───▶ closed(unauthenticated)
                             └─ 5 min unverified ▶ closed(access_unverified)
```

### Redis

| Key | Type | Expiry | Content |
|---|---|---|---|
| `coedit:roster:<page>` | hash by connection | field ignored after 25 s; key 60 s | user, name, avatar, email, role, client ID, last seen |
| `coedit:joins:<page>` | sorted set by time | 300 s | join or leave, user ID, name, avatar. No email, cursor or selection |
| `coedit:conn:<user>` | sorted set | 60 s | connection count limit |
| `coedit:watch:<type>:<id>` | sorted set of replicas | 60 s | which replicas have open embeds of this source |
| `coedit:export:<user>` | sorted set | 130 s per member | concurrent exports |
| `coedit:restore:<page>` | redlock | 60 s | serializes restores |
| `coedit:access-changed` | channel | – | page, user or project IDs to recheck |
| `coedit:source-changed` | channel | – | source type and ID only |

### Offline store (IndexedDB `plane-coedit-<user_id>`)

| Store | Key | Content |
|---|---|---|
| `pages` | page ID | Merged state of synchronized content, position, title, workspace slug, project ID, last opened |
| `queue` | auto-increment, indexed by page | Local update, creation time |
| `meta` | name | Schema version |

```text
edit ─▶ in memory ─▶ stored on device ─▶ sent ─▶ saved on server (entry removed)
                          │                └─ refused ─▶ held ─▶ copied and/or discarded
                          └─ write fails ─▶ warning, never shown as stored        │
                                               page unlocked ─▶ sent again ◀──────┘
```

The whole database is deleted at sign-out. One page's records are deleted when the server answers
`page_unavailable`. Embedded content is never written here.

## Embed reference (in the document)

| Node | Attributes | Validation |
|---|---|---|
| `issue-embed-component` (existing) | `id`, `entity_identifier`, `project_identifier`, `workspace_identifier`, `entity_name` | UUIDs or slug pattern; `entity_name` from a fixed list |
| `page-embed-component` (new) | `id`, `entity_identifier` | UUIDs |

No title or content attribute exists. The project and workspace on the existing node are ignored for access; the
API derives both from the source and requires it to belong to the current workspace.

## Requirement coverage

| Data | Requirements |
|---|---|
| `PageUpdate`, `PageCollabState` | FR-001, 008, 009, 012, 049, 050, 053 |
| `PageVersion` | FR-022, 034 to 040 |
| Session and lease | FR-002 to 007 |
| Roster and joins | FR-013 to 018 |
| Offline store | FR-019 to 025 |
| Embed reference | FR-026 to 033 |
| Template, audit | FR-045, 046, 054 |
| Coedit setting | FR-052 |
