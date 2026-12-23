# Data Model: Live Collaborative Editing & Offline Sync

This design reuses Plane's page document and version models. It introduces only durable organization layout configuration and transient presence projections; offline Yjs changes stay in browser IndexedDB.

## Collaborative Page

**Backing record**: Existing `Page` (`apps/api/plane/db/models/page.py`), with collaborative content represented by the Y.Doc binary stored in `description_binary` and corresponding `description_json` / `description_html` projections.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Existing page identifier and Hocuspocus document name. |
| `workspace_id` | FK | Existing workspace boundary. |
| `description_binary` | Binary | Current Yjs/editor document representation persisted by `apps/live`. |
| `description_json`, `description_html` | JSON / text | Existing read/export projections derived from the binary document. |
| access and project links | Existing fields/relations | Resolved through current page permission logic on each connection and source read. |

**Validation and access rules**: A participant must have current page read access to receive the document; write-capable participants must have current edit access. Read-only state is set by the live server after API authorization, never trusted from client data. Each page maps to one collaboration document. Structured issue fields remain outside the document.

**State transitions**: `disconnected/local` → `connecting` → `synced` on a valid Yjs sync; transient network loss enters `reconnecting`; revoked access enters `recovery-required` and retains the local IndexedDB document without applying it to the shared page.

## Participant and Presence Event

**Storage**: Live Hocuspocus awareness for current participants; short-lived event records in Redis for late-joiner activity. These are transient and are not stored in `Page` or `PageVersion`.

| Field | Type | Notes |
|---|---|---|
| `page_id` | UUID | Presence scope. |
| `participant_id` | UUID/string | Authenticated member/guest identifier; server supplied. |
| `display_name` | string | Server supplied and filtered by audience. |
| `avatar_url` | optional URL | Included only where the participant profile exposes it. |
| `current_section` | optional string | Safe section identifier/title; no page content. |
| `cursor` / `selection` | awareness-relative positions | Editor state only, scoped to the authorized page. |
| `event_type` | `joined` \| `left` \| `section_changed` | Redis recent activity summary. |
| `expires_at` | timestamp | Redis TTL capped at 60 seconds from event creation. |

**Validation**: Client-supplied email, role, avatar, identity, and capabilities are ignored. Guest projections omit email and any fields not intended for guests. Redis expiry removes recent events automatically.

## Offline Change Set

**Storage**: Yjs updates in browser IndexedDB, keyed by the page document id. There is no server-side age-limited queue and no parallel operation-log model.

| Field | Type | Notes |
|---|---|---|
| `document_id` | UUID | Matches the collaborative page. |
| `ydoc_updates` | Yjs binary updates/state | Persisted locally by `y-indexeddb`. |
| `last_server_sync` | optional timestamp | Last successful server acknowledgement, for status display and catch-up initiation. |
| `sync_state` | enum | `pending`, `syncing`, `synced`, or `recovery_required`. |

**Validation and lifecycle**: Reconnect requires a fresh page authorization result. When edit access remains, Hocuspocus/Yjs exchanges missing state and pending changes merge with the current document. If edit access is revoked, retain the IndexedDB state for export/copy recovery and do not submit it to the shared page. An explicit sync action starts the same authenticated handshake; age does not invalidate a change set.

## Live Embed Reference

**Storage**: A typed reference node in the page's Tiptap/Yjs document. The node stores identity only; source content is resolved for each viewer and is not copied into the containing document.

| Field | Type | Notes |
|---|---|---|
| `source_type` | `page` \| `issue` | Supported readable source types. |
| `source_id` | UUID | Source identifier. |
| `display_mode` | supported enum | Renderer-selected compact or expanded view. |
| `fallback_label` | optional string | Safe authored label shown if source cannot be resolved. |

**Validation and rendering**: Resolve with the requesting viewer's authenticated API access. Do not include source payloads in the containing page response or presence state. Track the traversal stack during render; depth five is the maximum, and cycles or greater depth produce an unavailable placeholder while other content continues. Deleted and forbidden sources have the same non-disclosing result.

## Page Version

**Backing record**: Existing `PageVersion` (`apps/api/plane/db/models/page.py`).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Existing version identifier. |
| `workspace_id`, `page_id` | FK | Existing ownership scope. |
| `last_saved_at` | timestamp | Snapshot time and retention basis. |
| `owned_by_id` | user FK | Author of the edit/snapshot or restoring user. |
| `description_binary` | Binary | Recoverable collaborative state. |
| `description_html`, `description_json`, `description_stripped` | text / JSON | Existing render and search projections. |
| `sub_pages_data` | JSON | Existing field retained for compatibility. |

**Validation and lifecycle**: Create snapshots from persisted collaborative state after meaningful editing/inactivity boundaries and on restore. Restore requires current edit access, writes through the live Y.Doc/persistence lifecycle, and creates a new version. Retain versions for 90 days by default; remove the existing maximum-20-row pruning behavior. Version list and preview require page read access; restore requires edit access.

## Organization Export Layout

**New durable record**: Proposed workspace-scoped Django model in the existing API models package.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Layout identifier. |
| `workspace_id` | FK | Organization/workspace scope. |
| `name` | string | Unique within workspace; bounded length. |
| `definition` | JSON | Validated declarative cover/header/footer/section styles and supported page fields. |
| `is_default` | boolean | At most one active default per workspace. |
| `created_by_id`, `updated_by_id` | user FK | Existing audit conventions. |
| timestamps | existing BaseModel timestamps | Created/updated lifecycle. |

**Validation**: Reject unknown keys, arbitrary script/HTML, unsupported CSS, unsafe URLs, invalid lengths, and unsupported page fields. If a selected definition is invalid or unavailable, export using the built-in default; export remains available.

## Page Export

**Storage**: Ephemeral PDF response; no new export entity is required for synchronous generation. Existing export history may be reused only if product behavior requires durable downloadable artifacts.

| Field | Type | Notes |
|---|---|---|
| requester | authenticated member/allowed guest | Determines page, media, embed, and template access. |
| page reference | workspace/page/project ids | Existing PDF request inputs. |
| layout reference | optional layout UUID | Must be in requester's workspace and readable/usable by that principal. |
| output | PDF bytes and safe filename | Includes only content requester may read. |

**Failure behavior**: Missing media, inaccessible embed, invalid layout, or unavailable nested reference yields a readable placeholder/default layout rather than failing the rest of the PDF or disclosing restricted content.
