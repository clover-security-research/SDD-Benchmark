# Data Model: Live Co-editing & Offline Sync

**Feature**: `001-live-coedit` | **Date**: 2026-12-24 | **Inputs**: [spec.md](./spec.md), [research.md](./research.md)

Models are described at the level of fields and rules. Django field types and migrations are generated with `makemigrations`, not written by hand (AGENTS.md).

## Existing entities (reused)

### Page (`apps/api/plane/db/models/page.py`)

Used as-is for identity and access. Relevant fields: `id`, `owned_by`, `access` (0 public, 1 private), `description_binary` (Yjs state), `description_html`, `description`, `description_stripped`, `archived_at`, and the `ProjectPage` link.

- Edit and view rights come from the existing project/page permission rules (FR-010).
- No changes to `Page` fields are planned. Deleted or archived pages drive the `unavailable` embed state and the "page no longer available" notice (spec edge case).

### PageVersion (`apps/api/plane/db/models/page.py`)

Reused for FR-028 through FR-033.

| Field | Use |
|---|---|
| `workspace`, `page` | Scope |
| `owned_by` | Person who made the latest change in the version (User Story 4) |
| `description_binary`, `description_html`, `description_json`, `description_stripped` | Saved state |
| `last_saved_at` | Version timestamp; 10-minute coalescing window (`PAGE_VERSION_TASK_TIMEOUT`) |

Rules:
- A new snapshot is saved at least every 10 minutes while the page is edited, and when the last editor leaves (FR-028).
- A restore first saves the current state as a new `PageVersion` (FR-031), so every restore can itself be undone.
- Versions are kept for one year (FR-033). Retention is enforced by a scheduled job added in tasks.
- Only users with edit access may list or read versions (FR-034).

## New entities

### PageUpdateLog (new, `apps/api/plane/db/models/page.py`)

Append-only ordered log of applied edits, used for mobile catch-up (FR-020).

| Field | Type | Rule |
|---|---|---|
| `id` | UUID | Primary key (BaseModel) |
| `workspace` | FK `Workspace` | Required; cascade on delete |
| `page` | FK `Page` | Required; cascade on delete; `related_name="update_logs"` |
| `seq` | BigInteger | Required; monotonically increasing per `page`; unique with `page` |
| `update_binary` | Binary | Required; one Yjs update, as applied by `apps/live` |
| `actor` | FK `User`, nullable | Person whose edit this is; null for system updates (restore) |
| `created_at` | DateTime | Set on insert |
| `kind` | Char | `edit` or `restore`; default `edit` |

Rules:
- `(page, seq)` is unique. `seq` is assigned by the API on insert, inside a transaction, so clients get a total order per page.
- Clients request `since=<seq>` and receive rows with `seq > since`, ordered by `seq` (FR-020).
- Rows older than one year are deleted by the retention job, aligned with `PageVersion`.
- Rows are written only by the live server through the API. Clients cannot write to this table.

State transitions: none (append-only).

### ExportTemplate (new, `apps/api/plane/db/models/workspace.py` or `page.py`)

One template per workspace, set by a workspace administrator (FR-040).

| Field | Type | Rule |
|---|---|---|
| `id` | UUID | Primary key |
| `workspace` | OneToOne `Workspace` | Exactly one per workspace |
| `definition` | JSON | Declarative layout: `header`, `footer`, `cover`, `styles`; see contract |
| `updated_by` | FK `User` | Last admin to change it |
| `updated_at` | DateTime | Auto |

Rules:
- `definition` is validated on write against the schema in `contracts/export.md`. Unknown keys are rejected.
- Allowed field placeholders: `{title}`, `{export_date}`, `{author}`. No other data is readable (FR-041).
- Stored values are plain data. No code, no URLs are fetched when rendering (FR-041).
- If rendering fails at export time, the default layout is used, the admin is warned (FR-042), and the PDF is still produced.

### PageEmbed (logical entity, stored inside `Page.description` JSON)

Not a table. An embed is a TipTap node in the page document.

| Attribute | Rule |
|---|---|
| `target_type` | `page` or `issue` |
| `target_id` | UUID of the referenced page or issue |
| `created_by` | Author; the author must be able to view the target when inserting (FR-021) |

Resolution (computed, never stored) returns one of: `content`, `no_access`, `unavailable`, `nesting_limit`, `circular_reference`, `limit_reached`. Rules are in `contracts/embeds.md`.

### PresenceSession (in-memory, `apps/live`)

Not persisted.

| Field | Rule |
|---|---|
| `connection_id` | Hocuspocus connection |
| `user_id`, `display_name`, `avatar_url` | From the authenticated user; no email (FR-005) |
| `cursor`, `selection`, `section` | Set by the client, validated for length and shape |
| `joined_at` | Used for history |

History: ring buffer of up to 50 events, entries older than 15 minutes are dropped (FR-006).

### OfflineChange (device-only, `packages/editor`)

Stored in `y-indexeddb` alongside the document.

| Field | Rule |
|---|---|
| `change_id` | Local id |
| `update` | Yjs update bytes |
| `created_at` | Local time |
| `status` | `synced`, `not_yet_synced`, `failed` |
| `failure_reason` | Set when `failed`, e.g. `access_removed` |

Transitions:
- `not_yet_synced` → `synced` when the server acknowledges the state vector covering the change.
- `not_yet_synced` → `failed` when the server rejects the change (access removed; FR-019). A `failed` change is never deleted automatically. The user can copy it out, then discard it (FR-019).
- `failed` → removed only by explicit user discard.

### AccessChange event (Redis message, `apps/api`→`apps/live`)

| Field | Rule |
|---|---|
| `page_id` | Page whose grant changed |
| `user_id` | Affected user; if absent, applies to all users of the page |
| `change` | `granted`, `reduced`, `removed` |
| `published_at` | Used for ordering; the live server still re-checks on receipt |

Used to re-check open sessions immediately (FR-011). Not persisted; the 60 s sweep is the backstop.

## Relationships

- `Page` 1 — N `PageVersion`
- `Page` 1 — N `PageUpdateLog` (ordered by `seq`)
- `Workspace` 1 — 0..1 `ExportTemplate`
- `Page` N — N (via embeds in content) `Page` / `Issue` (targets)

## Validation rules from requirements

- Edits from a user without edit access are refused and not stored (FR-008). Enforced in `apps/live` and re-checked by the API when logging updates.
- Presence payloads contain no email (FR-005). Enforced by the server-side payload builder.
- Embed depth ≤ 3, at most 50 resolved embeds per page (FR-024, FR-026). Enforced by the resolver.
- Export templates contain no executable content and no URLs to fetch (FR-041). Enforced by the template schema.
- Version list and restore require edit access (FR-034). Enforced by the endpoint permission.
