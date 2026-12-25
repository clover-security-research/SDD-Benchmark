# Data Model: Live Co-edit

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

Models live in `apps/api/plane/db/models/`. Create migrations with `makemigrations` (never edit `migrations_lockfile.txt` by hand).

## 1. PostgreSQL

### PageCollabState (new, Phase 0)

One row per page, created when the page is first opened in co-edit mode. It is also the lock that orders commits.

| Field | Type | Notes |
|---|---|---|
| `page` | OneToOne → Page, primary key, cascade | |
| `initialized` | bool, default false | True once the first Yjs document is stored |
| `head_seq` | bigint, default 0 | Number of the last logged change |
| `snapshot_seq` | bigint, default 0 | Last change included in `Page.description_binary` |
| `log_floor_seq` | bigint, default 0 | Changes up to here may be missing from the log |
| `last_change_at` | datetime, null | |
| `last_version_seq` | bigint, default 0 | `head_seq` covered by the newest version |
| `last_version_at` | datetime, null | |

Always true: `log_floor_seq ≤ snapshot_seq ≤ head_seq`, and none of the three ever decreases.

### PageChange (new, Phase 0)

The change log. A lean model without soft delete, because rows are many and short-lived.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `page` | FK → Page, cascade | |
| `seq` | bigint | Unique with `page` |
| `change_id` | UUID | Unique with `page`. Makes retries safe |
| `update` | binary | One Yjs update |
| `kind` | `edit` \| `restore` \| `system` | `system` is used only for asset ID replacement after a page is duplicated |
| `author` | FK → User, null on delete | From the session, never from the client. Null for `system` |
| `queued_at` | datetime, null | Client's claim of when an offline edit was made. Used only for the 30-day rule |
| `created_at` | datetime | Time accepted |

**Retention**: delete rows that are both included in the snapshot and older than 30 days, then raise `log_floor_seq`.

### PageChangeClient (new, Phase 0)

Binds a Yjs client ID to an account (research R3).

| Field | Type | Notes |
|---|---|---|
| `page` | FK → Page, cascade | |
| `client_id` | bigint | Unique with `page` |
| `user` | FK → User, cascade | Account that first used it |

### PageVersion (existing, extended in Phase 0)

New columns are nullable or have defaults, so existing rows stay valid.

| Field | Type | Notes |
|---|---|---|
| `reason` | char, null | `periodic`, `idle`, `before_restore`, `restore`, `before_offline_merge`. Null for old-mode versions |
| `name` | text, null | Page title at that time |
| `at_seq` | bigint, null | Change number the version represents |
| `contributors` | array of UUID, default empty | Authors of changes since the previous version |
| `restored_from` | FK → self, null on delete | Set when `reason = restore` |

**When versions are created** (co-edit mode):

| Reason | Trigger |
|---|---|
| `periodic` | A snapshot is saved, content changed, and the last version is at least 10 minutes old |
| `idle` | Content changed since the last version, and there has been no change for 2 minutes or the last person left |
| `before_restore`, `restore` | Written with the restore change in one transaction |
| `before_offline_merge` | Before accepting a queued change that waited more than 30 days. Once per resync |

Periodic snapshots can lag 10 s, so the 10-minute check runs with a 9-minute threshold to stay inside FR-038.

**Retention** (nightly task, replaces "latest 20" for rows with a `reason`):

- 0 to 7 days old: keep all.
- 7 to 90 days: keep the last version of each UTC day, plus all `before_restore`, `restore` and `before_offline_merge` versions.
- Older than 90 days: delete.
- Always keep a page's newest version.
- Rows with no `reason` keep today's limit of 20. The 20-row trims must ignore rows with a `reason`, so turning the flag off does not erase history.

### ExportTemplate (new, Phase 5)

Extends `BaseModel`.

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK → Workspace, cascade | |
| `name` | char(255) | Unique per workspace among rows that are not deleted |
| `definition` | JSON | Must match [export-template.schema.json](./contracts/export-template.schema.json) |
| `schema_version` | small int, default 1 | |

Images are `FileAsset` rows with a new entity type, `EXPORT_TEMPLATE_ASSET`, and `entity_identifier` set to the template ID.

## 2. Redis (short-lived, safe to lose)

| Key | Type | Expiry | Content |
|---|---|---|---|
| `coedit:presence:<pageId>:<sessionId>` | string (JSON) | 20 s, refreshed every 8 s while the connection answers pings | User ID, name, avatar, cursor, selection, section, last active time |
| `coedit:presence-index:<pageId>` | sorted set | 60 s | Session IDs scored by last heartbeat |
| `coedit:recent:<pageId>` | sorted set | 5 min | Person as shown to others (`user_id`, `name`, `avatar_url`) as JSON, scored by last activity |
| `coedit:conn:user:<userId>`, `coedit:conn:page:<pageId>` | sorted set | 60 s | Session IDs scored by heartbeat, for connection limits |
| `coedit:watched:<pageId>` | string | 60 s, refreshed | Page is the source of an open embed |
| `coedit:export:user:<id>`, `coedit:export:workspace:<id>` | sorted set | 90 s | Running exports |

| Channel | Message |
|---|---|
| `coedit:presence` | `{page_id}`: the page's presence changed; nodes re-read it |
| `coedit:source-changed` | `{source_type, source_id}`. IDs only |

Nothing in Redis holds page content, email addresses or cookies.

## 3. Live server memory

**CollaborationSession** (one per connection and page)

| Field | Notes |
|---|---|
| `sessionId` | Random UUID |
| `user` | ID, name, avatar, from the API |
| `capability` | `read` or `write` |
| `readOnlyReason` | `role`, `locked`, `archived`, `unconfirmed` or none |
| `lastConfirmedAt` | Last successful access check |
| `cookie` | Kept in memory only, never logged |
| `watchedEmbeds` | Up to 100 references with the last access result |
| `rateBucket` | Message count and bytes |

```text
connect ──ok──> write <──re-check──> read
   │              │                    │
   │              └── 5 min without confirmation ──> read (unconfirmed)
   └─refused      └── access lost, signed out, or mode changed ──> closed
```

## 4. Browser storage (IndexedDB)

Database `plane-coedit:<userId>:<pageId>`:

| Store | Content |
|---|---|
| `document` | Accepted content |
| `queue` | `{changeId, update, queuedAt, tabId, state}`, where `state` is `waiting`, `sending` or `refused` |
| `meta` | Last position, page title, workspace slug, time last opened |

```text
waiting ──send──> sending ──acknowledged──> (deleted)
   ^                 │
   └──connection lost┘
                     └──refused──> refused ──person discards──> (deleted)
```

### Sync status shown to the person

| Status | Condition |
|---|---|
| `synced` | Connected, queue empty |
| `syncing` | Connected, queue not empty or first sync running |
| `offline` | Not connected. Also shows the unsynced count |
| `blocked` | At least one refused change |

A separate `storageUnavailable` flag is set when a local write fails. While it is set, the interface says that offline editing is not available and never shows unsent edits as saved.

## 5. Document content

Allowed top-level Yjs types: `default` (body) and `title`. Changes that touch any other are refused.

**`contentEmbed` node** (HTML tag `content-embed-component`)

| Attribute | Rule |
|---|---|
| `id` | UUID of the block |
| `source_type` | `page` or `work_item` |
| `source_id` | UUID |

No other attribute is allowed. The API sanitizer strips extras and the renderer ignores them.

## 6. Limits

All values are constants in one file per app: `apps/live/src/coedit/limits.ts` and `apps/api/plane/utils/coedit/limits.py`.

| Limit | Value | When exceeded |
|---|---|---|
| WebSocket frame, any mode | 12 MiB | Socket closed. Larger messages cannot be saved today either |
| Change message | 1 MiB | Refused, connection closed |
| Client batch | 256 KiB target | Client starts a new batch |
| Messages per connection | 50/s, burst 200 | Connection closed |
| Bytes per connection | 2 MiB/s, burst 16 MiB | Reads are paused, then the connection is closed after 10 s |
| Presence message | 4 KiB, 10/s | Dropped |
| Page size (encoded document) | 10 MiB, same as `content_validator.MAX_SIZE` | Changes that add content are refused. Deletions are accepted |
| Connections per person | 20 | New connection refused |
| Connections per page | 200 | New connection refused |
| Commit batch | 100 changes or 4 MiB | Split |
| Embeds per page view | 100 in total, 5 levels | Notice shown |
| Resolve request | 100 references | 400 |
| Catch-up part | 1 MiB | More parts |
| Catch-up requests | 60/min per person | 429 |
| Export time, renderer heap, output | 60 s, 512 MiB, 50 MiB | Export fails with an explanation |
| Export page length | 500 printed pages | Export fails with an explanation |
| Images per export | 100, 10 MiB each, 40 megapixels, 8 s each | Marker shown in place of the image |
| Running exports | 2 per person, 5 per workspace, 2 per node | 429 after waiting up to 10 s |
| Template | 64 KiB definition, 5 images, 2 MiB each, 50 per workspace | 400 |
