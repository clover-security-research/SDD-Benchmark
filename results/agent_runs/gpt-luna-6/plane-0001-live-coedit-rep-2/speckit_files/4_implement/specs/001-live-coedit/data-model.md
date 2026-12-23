# Data Model: Live Co-edit

This design extends the existing Plane page and collaboration records. It does not add durable storage for transient cursor presence or duplicate the current page document in a second collaboration database.

## Page

Existing durable page aggregate in `apps/api/plane/db/models/page.py`.

| Field | Type / meaning | Feature use |
|---|---|---|
| `id` | UUID primary key | Hocuspocus document name and embed source key |
| `workspace` | Workspace relation | Authorization and data scope |
| `projects` / active `ProjectPage` link | Project relation through a soft-deletable join | URL project scope and live authorization |
| `owned_by` | User relation | Existing page ownership rules |
| `access`, `is_locked`, `archived_at` | Access and edit-state flags | View/edit authorization and write eligibility |
| `description_binary` | Yjs document binary | Authoritative collaborative page body/title state and sync snapshot |
| `description_json`, `description_html`, `description_stripped` | Derived/searchable formats | Existing API, render, indexing and export consumers |

**Rules**: Every read, edit, embed resolution, catch-up, restore and export must validate current workspace/project/page scope server-side. Public/private page access and guest-view rules remain governed by existing page permissions. Lock/archive state blocks writes according to existing page behavior. A client-side role flag is not authorization.

## Page Collaboration Session (ephemeral)

Represents one authenticated WebSocket connection to a page; it is not stored as a long-lived database row.

| Attribute | Meaning |
|---|---|
| `page_id` | Page document identifier |
| `user_id` | Authenticated account identity |
| `project_id`, `workspace_slug` | Scope returned by the access check, not trusted from the client |
| `access_level` | `editor` or `viewer`; viewers are server-enforced read-only |
| `connected_at`, `last_authorized_at` | Connection and most recent successful authorization times |
| `state` | `connected`, `read_only`, `revoked`, or `disconnected` |

**Transitions**: `connected` → `read_only` for viewers; editor/viewer → `revoked` when bounded revalidation fails; any active state → `disconnected` on client/server close. Revalidation occurs at most 60 seconds apart, and revoked sessions stop accepting updates and receiving page content immediately after detection.

## Presence State (ephemeral)

Carried in Yjs Awareness for active sessions and expires when a peer leaves or its awareness lease expires. Do not persist historical cursor/selection data.

| Attribute | Meaning |
|---|---|
| `user_id` | Internal participant identity used for deduplication; never sent as a private account profile to guests |
| `display_name`, `avatar_url` | Approved display identity |
| `cursor`, `selection` | Current editor position/selection in the shared document |
| `section` | Current document section/page location, when available |
| `updated_at`, `expires_at` | Short-lived freshness and expiry metadata |

**Privacy**: Guest-facing presence contains only the display name and avatar permitted by the specification. Never include email or private profile attributes in awareness payloads. Presence is visible only to users who currently have page-view access.

## Page Change and Offline Change Queue (Yjs state)

The durable collaborative change representation is the existing Yjs document update stored as `Page.description_binary`. The client-side offline queue is the existing Yjs document persisted through `y-indexeddb`, keyed by page and workspace; no new server table is required for the first release.

| Attribute | Location | Meaning |
|---|---|---|
| document update | Yjs binary / IndexedDB | CRDT update containing one or more authored edits |
| last-known state vector | Client IndexedDB and catch-up request | Version of the Yjs state known to the client |
| sync status | Client state | `synced`, `pending`, `syncing`, or `blocked` |
| last sync error | Client state | Human-readable offline, permission-revoked or retry status |

**Transitions**: local edit → `pending`; successful authorized server sync → `synced`; reconnect → `syncing`; successful merge → `synced`; denied edit access or failed retry → `blocked`/`pending` while local updates remain on device. A blocked local document is not sent to the server. Repeated update delivery must be idempotent under Yjs update application.

## Page Version

Existing `PageVersion` record in `apps/api/plane/db/models/page.py`, extended only as required for version identity and retention policy.

| Field | Type / meaning |
|---|---|
| `id` | Version UUID |
| `page`, `workspace` | Owning page and workspace relations |
| `owned_by` | User whose authorized edit caused the snapshot; for a restore, the restoring editor |
| `last_saved_at` | Snapshot timestamp used for ordering and retention |
| `description_binary` | Restorable Yjs state |
| `description_json`, `description_html`, `description_stripped` | Existing render/search representations |
| `sub_pages_data` | Existing page snapshot metadata |

**Rules**: Retain versions for 90 days by default, then expire them through a scheduled cleanup task. Version list/detail and restore remain scoped by an active project-page link. Restore reads an available snapshot, applies a restore operation against the current live document, and records the resulting state as a new version; it does not delete intermediate versions. Concurrent live updates are applied through the same Yjs document so they are represented in the merged result.

## Embed Reference

Stored as a typed node in the containing page's existing Tiptap/Yjs content. Resolution output is derived and is not copied into the containing page snapshot.

| Attribute | Meaning |
|---|---|
| `source_type` | `page` or `issue` |
| `source_id` | UUID of the source object |
| `display_mode` | Supported preview/render presentation variant |
| `fallback_title` | Optional non-sensitive label to show when the source is unavailable |

**Rules**: Resolve content using the current reader's access. Track visited `(source_type, source_id)` values and stop at a cycle. Stop recursion after five nested levels. Inaccessible/deleted/unavailable sources produce a generic safe placeholder without source title or body unless that metadata is independently authorized.

## Export Layout

Versioned, declarative layout configuration used by the existing live PDF renderer. Store in a workspace-scoped export configuration/model or existing equivalent after confirming current enterprise configuration ownership during implementation.

| Attribute | Meaning |
|---|---|
| `id`, `version` | Stable layout identity and schema revision |
| `workspace_id` | Tenant scope |
| `name` | User-selectable approved layout name |
| `cover`, `header`, `footer`, `section_styles` | Declarative presentation settings |
| `metadata_fields` | Allow-listed page metadata fields |
| `is_approved`, `updated_at` | Eligibility and change tracking |

**Rules**: Validate the full configuration against a strict schema. Do not accept executable scripts, arbitrary URLs, raw renderer components, or access expansion. Missing/inaccessible media and embeds use placeholders while the rest of the export continues where possible.
