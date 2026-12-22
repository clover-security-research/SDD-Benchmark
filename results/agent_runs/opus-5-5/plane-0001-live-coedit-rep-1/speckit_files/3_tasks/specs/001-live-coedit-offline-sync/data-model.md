# Data Model: Live Co-edit

**Feature**: `001-live-coedit-offline-sync` | **Date**: 2026-11-29

All persistent models are Django models in `apps/api/plane/db/models/`. They inherit `BaseModel`, which provides UUID `id`, `created_at`, `updated_at`, `created_by`, `updated_by`, and soft-delete `deleted_at`, unless noted otherwise. They ship in **one migration** generated with `uv run python manage.py makemigrations db -n coedit_live_state_updates_templates`, and `migrations_lockfile.txt` is committed with it. Ephemeral state lives in live-server memory or in Redis, as noted.

## Persistent entities

### PageLiveState *(new, `db/models/page.py`)*

This is the authoritative per-page sequence counter and the bookkeeping for co-edit. It has a one-to-one link with `Page` and is created lazily on the first co-edit store.

| Field | Type | Notes |
|---|---|---|
| `page` | OneToOne → `Page` (`CASCADE`, `primary_key=True`) | |
| `workspace` | FK → `Workspace` | Denormalised for scoping. |
| `seq` | `BigIntegerField`, default 0 | Incremented by exactly 1 per persisted store. |
| `last_update_at` | `DateTimeField`, null | Time of the latest `PageUpdate`. |
| `last_version_seq` | `BigIntegerField`, default 0 | `seq` at the last captured version. |
| `last_auto_version_at` | `DateTimeField`, null | Drives the 10-minute rule. |
| `compacted_before_seq` | `BigIntegerField`, default 0 | Updates below this seq were pruned, so catch-up must do a full reload. |

**Rules**: `seq` is mutated only inside `select_for_update()` on this row (FR-041). There is no soft delete. The row is deleted when the page is permanently deleted.

### PageUpdate *(new)*

An append-only log of incremental Yjs updates, one per persisted store. It is the source for mobile catch-up and for contributors.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | |
| `page` | FK → `Page` (`CASCADE`) | |
| `workspace` | FK → `Workspace` | |
| `seq` | `BigIntegerField` | **Unique together `(page, seq)`**. |
| `update` | `BinaryField` | Output of `Y.encodeStateAsUpdate(doc, prevStateVector)`. |
| `actor_ids` | `ArrayField(UUIDField)` | Users whose connections changed the doc since the previous store. This is set by the live server from the authenticated context and is never taken from the client (FR-010). |
| `created_at` | `DateTimeField` (auto) | |

**Index**: `(page, seq)`. **Retention**: a nightly `compact_page_updates` task deletes rows older than 30 days and raises `PageLiveState.compacted_before_seq`. No soft delete is used, because the table is append-only.

### PageVersion *(extended, existing)*

| New field | Type | Notes |
|---|---|---|
| `version_type` | `CharField(choices=auto, pre_restore, restore)`, default `auto` | Existing rows backfill to `auto`. |
| `seq_at_capture` | `BigIntegerField`, null | `PageLiveState.seq` when captured. Null for legacy rows. |
| `contributors` | `ArrayField(UUIDField)`, default `[]` | Union of `PageUpdate.actor_ids` since the previous version. |
| `source_version` | FK → self, null (`SET_NULL`) | Set for `restore` (the version restored) and for `pre_restore` (the version about to be restored). |
| `restored_by` | FK → User, null | For `restore` only. |

**Constraint**: `UniqueConstraint(page, seq_at_capture, version_type, condition=seq_at_capture IS NOT NULL)`, which prevents duplicate captures across nodes and workers (FR-041).
**Content**: `description_binary`, `description_html` and `description_json` hold the doc as stored. Embed nodes carry references only (FR-024).
**Retention (flag on)**: keep all versions from the last 30 days, plus the newest version per UTC day for up to 365 days. Delete the rest (`prune_page_versions`, nightly). The legacy cap of 20 versions applies only when the `versions` phase is off.
**State transitions**: version rows are immutable after creation. A restore creates two rows: first `pre_restore` (the current state), then `restore` (the content of `source_version`, recorded after live applies it).

### PageOfflineDraft *(new)*

Links a user's stale offline content, preserved as a private page, to the original page (FR-011).

| Field | Type | Notes |
|---|---|---|
| `page` | FK → `Page` (`CASCADE`) | The original page. |
| `draft_page` | OneToOne → `Page` (`CASCADE`) | A new page with `access=PRIVATE`, `owned_by=request.user`, in the same project, named "{original name} (offline copy {date})". |
| `workspace` | FK → `Workspace` | |
| `owned_by` | FK → User | Always `request.user`. |
| `client_draft_id` | UUID | **Unique together `(owned_by, client_draft_id)`**, which makes retries idempotent (FR-012). |
| `offline_since` | `DateTimeField` | Reported by the client. Informational only. |

**Validation**: the creator must currently be able to **read** the original page and be allowed to create pages in its project (member role or higher). Otherwise the server returns 404 or 403, and the content stays local on the device (FR-009).

### PageExportTemplate *(new)*

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK → `Workspace` | |
| `name` | `CharField(255)` | **Unique together `(workspace, name)`** among rows that are not deleted. |
| `description` | `TextField`, blank | |
| `definition` | `JSONField` | Declarative layout. See [contracts/export-template-schema.md](./contracts/export-template-schema.md). |
| `is_default` | `BooleanField`, default false | At most one default per workspace (partial unique constraint). |
| `schema_version` | `PositiveSmallIntegerField`, default 1 | |

**Validation (FR-034)**: nested DRF serializers reject unknown keys, unknown block types, placeholders outside the allow-list, external image URLs whose host is not on `COEDIT_EXPORT_IMAGE_HOSTS`, more than 200 blocks, string fields longer than 2,000 characters, and definitions larger than 64 KiB once serialised.
**Permissions**: create, update and delete require workspace admin. List and retrieve are open to workspace members.

### CoeditAuditEvent *(new)*

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK → `Workspace` | |
| `actor` | FK → User, null | Null for anonymous portal exports. |
| `event_type` | `CharField(choices=restore, export, template_created, template_updated, template_deleted, edit_refused, connection_refused)` | |
| `page_id` | UUID, null | Stored as a plain UUID, not a foreign key, so the audit row survives page deletion. |
| `metadata` | `JSONField` | For example `{template_id, source_version_id, reason, close_code, node}`. Never contains page content. |
| `created_at` | `DateTimeField` | |

**Index**: `(workspace, created_at)`, `(page_id, created_at)`. Rows are append-only and there is no soft delete.

### Instance configuration keys *(existing `InstanceConfiguration`)*

| Key | Default | Meaning |
|---|---|---|
| `FEATURE_COEDIT` | `""` | Comma-separated enabled phases: `multiwriter,presence,offline,embeds,versions,export,catchup`. |
| `FEATURE_COEDIT_WORKSPACES` | `""` | Optional comma-separated workspace slug allow-list. Empty means all workspaces. |
| `COEDIT_EXPORT_IMAGE_HOSTS` | `""` | Admin allow-list of external image hosts (`example.com`, `*.cdn.example.com`). |

Django settings (env): `LIVE_SERVER_SECRET_KEY`, which must match `apps/live`, and `LIVE_URL` (existing).

## Ephemeral entities *(live server)*

### Connection context (`HocusPocusServerContext`, extended)

| Field | Source | Notes |
|---|---|---|
| `userId`, `cookie`, `workspaceSlug`, `projectId`, `documentType` | Existing | |
| `displayName`, `avatarUrl` | `/api/users/me/` at auth | Email is **never** copied into context (FR-015). |
| `coeditPhases` | `live-access` response | Decided per connection. |
| `lastValidatedAt` | Set at auth and after each re-validation | Must stay under 60 s (FR-005). |
| `awarenessClientId` | First awareness entry seen | Later awareness entries for other IDs are rejected (FR-017). |
| `staleOffline` | Set at auth from `lastSyncedSeq` against `last_synced_at` | Gates the initial client diff (FR-011). |
| `rateBucket`, `strikes` | `MessageGuard` | FR-006. |

**Access state machine per connection**:

```text
           auth ok (edit)                 revoke edit / lock / archive
[connecting] ──────────────► [editable] ───────────────────────────────► [read-only]
     │  auth ok (view)            │                                         │
     ├────────────────────────────┼──────────► [read-only]                  │
     │ auth fail                  │ lost read / session revoked /           │ lost read / session revoked
     ▼                            ▼ page deleted                            ▼
 [refused 4401/4403]          [closed 4403] ◄──────────────────────────── [closed 4403]
 Any upgrade (unlock, role raised) → `access_changed` → client reconnects → [connecting]
```

### Presence state

- Yjs awareness (per client): `{cursor?: RelativePosition, selection?: {anchor, head}, section?: string ≤ 120 chars}`. No other keys are allowed, and the whole state must be ≤ 4 KiB.
- Identity map (per document): `clientID → {user_id, display_name, avatar_url, color}`. The server assigns it; `color` is derived from a hash of `user_id`.
- Activity trail (per document): a ring buffer of `{user_id, kind: join|leave|edit, section?, at}`, pruned to entries newer than 10 minutes and kept in memory only (FR-018).

### Embed index (per loaded document)

`Set<"page:{uuid}" | "work_item:{uuid}">` is rebuilt from the XmlFragment on each store and used to route `embed_invalidate` messages.

### Export job (per request)

`{requestId, userId | anonymous(ip), pageId, templateId?, startedAt, status: queued|rendering|done|failed, failure?: timeout|too_large|rate_limited|validation}`. It is held in memory and in a worker thread only. The outcome is written to `CoeditAuditEvent`.

## Client-side entities *(browser IndexedDB, `packages/editor`)*

| Store | Key | Content | Lifecycle |
|---|---|---|---|
| `plane:{userId}:page:{pageId}` (y-indexeddb) | — | Full local Yjs doc. | Deleted on logout (FR-013). Legacy `{pageId}` databases are deleted on login. |
| `plane:{userId}:coedit-meta` | `pageId` | `{lastSyncedStateVector, lastSyncedSeq, firstUnsyncedAt, pendingCount, blockedReason?: "access_lost"\|"page_deleted"\|"manual_merge"}` | Updated on each `persisted` acknowledgement and deleted on logout. |
| `plane:{userId}:coedit-unsynced` | `pageId` | `{pendingUpdate: Uint8Array, capturedAt, reason}`. This holds edits that could not be applied, kept for copy and export. | Cleared by the user, or deleted on logout. |

## Relationships

```text
Workspace 1─* Page 1─1 PageLiveState
                 │ 1─* PageUpdate
                 │ 1─* PageVersion ─(source_version)→ PageVersion
                 │ 1─* PageOfflineDraft ─1─1→ Page (draft_page)
Workspace 1─* PageExportTemplate
Workspace 1─* CoeditAuditEvent
Page ⟶ (embed refs inside description, not FKs) ⟶ Page | Issue, same workspace only
```
