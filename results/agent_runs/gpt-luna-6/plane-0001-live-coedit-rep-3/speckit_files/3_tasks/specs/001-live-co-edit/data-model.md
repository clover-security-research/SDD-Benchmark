# Data Model: Live Collaborative Editing and Offline Sync

This design reuses Plane's page and version records. It adds only constrained export-template persistence; live presence and offline state remain ephemeral or client-local. Database fields below describe the logical model, not a proposed migration layout for every current field.

## Page

**Storage**: Existing Django `Page` model in `apps/api/plane/db/models/page.py`.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Existing page identifier and Hocuspocus document name. |
| `workspace_id` | UUID | Existing tenant scope. |
| `description_binary` | binary | Canonical serialized Yjs/Tiptap collaborative document. |
| `description_json` | JSON | Derived TipTap document used by API and renderers. |
| `description_html` | text | Derived HTML used for compatibility and page previews. |
| `owned_by_id` | user FK | Existing owner and version attribution context. |
| `access`, lock/archive fields | existing values | Existing page visibility and edit constraints. |
| `updated_at` | timestamp | Current head freshness metadata; pair with a Yjs state vector for conditional restore. |

**Relationships**: Page links to projects through active `ProjectPage` rows. Access is resolved using workspace, project membership, role, page visibility, owner, guest settings, and lock/archive rules in the existing permission layer.

**Invariants**: All three description representations are updated from the same Y.Doc persistence snapshot. Read-only connections may receive document updates but cannot submit them. No export or embed path may use a cached source payload without rechecking the requester.

## Page Collaboration Session

**Storage**: Ephemeral Hocuspocus connection/document state. No durable session row.

| Field | Type | Notes |
|---|---|---|
| `page_id` | UUID | The page document being joined. |
| `user_id` | UUID | Authenticated user checked by Django. |
| `workspace_slug` / `project_id` | string / UUID | Resolved by the permission endpoint, not trusted from client claims. |
| `permission` | enum `read_only \| edit` | Revalidated while connected; revoked read permission closes the socket. |
| `connected_at` | timestamp | In-memory session metadata for observability. |

**Validation**: Check `view` access on each join and current edit permission before accepting edits. Revalidate each active session within 30 seconds, so enforcement remains below the 60-second specification limit. On closure remove the participant's awareness state.

## Presence State and Awareness History

**Storage**: Active state in Hocuspocus/Yjs awareness; a minimal recent-activity projection in Redis with a five-minute TTL. No PostgreSQL history.

| Field | Type | Notes |
|---|---|---|
| `page_id` | UUID | Redis key scope. |
| `user_id` | UUID | Used to reconcile multiple tabs and remove disconnected participants. |
| `display_name` | string | Display-safe name from the authenticated user profile. |
| `avatar_url` | optional URL | Only when a profile avatar exists and is permitted. |
| `section` | optional string | Current page section/heading identifier. |
| `cursor` / `selection` | optional editor position | Ephemeral editor awareness only; validate shape and bounds before broadcast. |
| `last_active_at` | timestamp | Used to expire history at five minutes. |

**Privacy rules**: Do not place email addresses, cookies, tokens, or page source content in awareness. Guest-facing presence only includes the fields allowed to published-page guests. Redis entries expire automatically after five minutes; disconnect clears active awareness immediately.

## Page Change

**Storage**: A logical Yjs update in the in-memory shared Y.Doc, then in the serialized `Page.description_binary`; no new per-edit SQL table.

| Attribute | Meaning |
|---|---|
| Yjs struct/update | CRDT operation for text, blocks, or title, merged by Yjs. |
| Yjs client clock/state vector | Monotonic document position used for idempotent sync and catch-up. |
| writer | Authenticated Hocuspocus session; server authorizes before accepting the update. |
| offline status | Local IndexedDB state until acknowledged by the live provider. |

**Validation/state transitions**: Local edit → queued in IndexedDB while disconnected → submitted after reauthorization → merged with current shared document → acknowledged and persisted. Reapplying the same Yjs update is idempotent. If current access is read-only or revoked, do not submit local writes; preserve the local document and expose recovery/copy options.

## Embed Reference

**Storage**: A typed TipTap node in the page Y.Doc. The source content is not copied into the parent page.

| Field | Type | Validation |
|---|---|---|
| `source_type` | enum `page \| issue` | Required; only supported source kinds. |
| `source_id` | UUID | Required. |
| `workspace_id` | UUID/string | Required for scoped source lookup; validated server-side. |
| `project_id` | UUID, optional | Required by the issue source resolver and page lookups where needed. |
| `display_mode` | enum | Optional allowlisted presentation value. |

**Relationships**: Parent page contains zero or more references. At render time, each reference resolves to a transient permission-filtered source view. References can recursively contain further references up to depth five.

**Validation/state**: Track visited `(source_type, source_id)` pairs in the current resolution path. Return a safe placeholder for access denied, deletion, fetch failure, a cycle, or depth > 5. Never include the source title/body for denied references.

## Page Version

**Storage**: Existing Django `PageVersion` in `apps/api/plane/db/models/page.py`.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Version identifier. |
| `workspace_id`, `page_id` | UUID/FK | Tenant and page scope. |
| `description_binary`, `description_json`, `description_html` | binary/JSON/text | Snapshot of one consistent document head. |
| `owned_by_id` | user FK | Author to display in history. |
| `last_saved_at` | timestamp | Time the snapshot was committed. |
| `sub_pages_data` | JSON | Existing related page metadata snapshot. |

**Lifecycle**: Preserve the current API list/detail shape and existing retention policy unless product changes it. Capture snapshots on the established periodic/inactivity schedule from the canonical live persistence boundary, not only the standard page REST PATCH path. A restore creates a current-head backup/version before applying the selected version. The restore request includes the expected head state vector; a mismatch yields a conflict rather than an overwrite.

## Export Template

**Storage**: New constrained Django model under the existing page/document domain (or the existing workspace settings model if repository ownership review places configuration there). The persisted representation is declarative JSON; administrators edit it through the existing admin application and API.

| Field | Type | Validation |
|---|---|---|
| `id` | UUID | Stable template identifier. |
| `workspace_id` | UUID/FK | Organization/workspace that owns the setting. |
| `name` | bounded string | Required, unique within owner scope. |
| `is_active` | boolean | At most one default template per scope. |
| `layout` | JSON object | Allowlisted cover/header/footer/section style settings only. |
| `metadata_fields` | string array | Allowlisted values such as page title, export date and author. |
| `created_by_id`, `updated_by_id` | user FKs | Authorized enterprise administrator audit fields. |
| timestamps | timestamps | Existing model timestamp convention. |

**Validation rules**: Reject unknown keys, unsupported CSS/layout values, oversized values and arbitrary expressions or markup. Rendering consumes parsed typed data only; it does not evaluate templates as code. When no approved template is configured, use current default PDF layout.

## Catch-up Position

**Storage**: Client-maintained opaque base64 Yjs state vector; no new row or server session.

| Field | Type | Notes |
|---|---|---|
| `page_id` | UUID | Catch-up request target. |
| `state_vector` | base64 bytes | Client's last-known Yjs struct clocks; validate size and decode before use. |
| `server_state_vector` | base64 bytes | Current position returned with a delta. |
| `update` | base64 bytes | Yjs update relative to the requested state vector. |
| `full_refresh_required` | boolean | True when no safe incremental delta can be produced. |

**Validation/state**: Require current page read access. An empty update with the same vector is a successful no-op. Merge returned bytes into the local Y.Doc and persist the new local vector. A full-refresh response instructs the client to fetch the current authorized document; it is not an authorization bypass.
