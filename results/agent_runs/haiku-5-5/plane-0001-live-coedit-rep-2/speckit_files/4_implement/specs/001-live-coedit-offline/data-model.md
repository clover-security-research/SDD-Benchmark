# Data Model: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Persisted entities are Django models in `apps/api/plane/db/models/page.py` (new `ExportTemplate` in the same module, or in `apps/api/plane/db/models/export.py` if the team prefers one file per area). All new models inherit `BaseModel` (`id`, `created_at`, `updated_at`, `deleted_at`), as `PageVersion` does. Ephemeral entities live in Redis or in the client and have no table.

## Persisted entities

### Page (existing — modified)

| Field | Change | Notes |
|-------|--------|-------|
| `change_seq` | **add** `BigIntegerField(default=0)` | Head of the per-page change sequence. Incremented under `select_for_update` by the change writer (R-006). |
| `description_binary`, `description_html`, `description_json` | unchanged | Current content, written by Hocuspocus `storeDocument`. |

Access rules are unchanged: the existing read and edit permissions (`ProjectPagePermission`, `PageLiveAccessEndpoint`).

### PageChange (new)

One accepted change batch to a page, attributed and ordered. Feeds live updates after reconnect, offline merges, catch-up, and history (spec Key Entities: Change).

| Field | Type | Constraints | Purpose |
|-------|------|-------------|---------|
| `workspace` | FK `db.Workspace` | not null, CASCADE | Scoping (as other page tables) |
| `page` | FK `db.Page`, related `page_changes` | not null, CASCADE | Owner page |
| `seq` | `BigIntegerField` | not null | Position in the page's single order (FR-047). Unique with `page`. |
| `author` | FK `AUTH_USER_MODEL`, `PROTECT`-free (`SET_NULL`) | nullable | Attribution (FR-007). Null only when the user is deleted; the row stays for audit. |
| `update_binary` | `BinaryField` | not null | The Yjs update (or restore diff). Replayable with `Y.applyUpdate`. |
| `update_hash` | `CharField(64)` (SHA-256 hex) | not null | Idempotency key for re-sent pending updates (FR-022). Unique with `page`. |
| `kind` | `CharField(16)` choices `edit`, `restore` | default `edit` | Distinguishes restores in history. |
| `created_at` | `DateTimeField` | auto | Used for 30-day retention (R-006). |

Constraints and indexes:
- `UniqueConstraint(fields=["page", "seq"])`, named `page_change_unique_page_seq`.
- `UniqueConstraint(fields=["page", "update_hash"])`, named `page_change_unique_page_hash`.
- Index `(page, seq)` for "after N" queries (covered by the unique constraint).
- Index `(created_at)` for the 30-day cleanup.

State: append-only. Rows are never updated. Deleted only by the retention cleanup.

Validation rules:
- `update_binary` must decode as a Yjs update (checked by the writer; a malformed update is rejected and not stored, with an error logged).
- `seq` is assigned by the writer, never by the client.

### PageVersion (existing — modified)

| Field | Change | Notes |
|-------|--------|-------|
| `trigger` | **add** `CharField(16)` choices `auto`, `restore`; default `auto` | Restores are recorded as versions (FR-033). |
| `change_seq` | **add** `BigIntegerField(null=True)` | The `Page.change_seq` at snapshot, so a version can be placed in the change order. |
| `owned_by` | unchanged | Author of the last change in the version (FR-032). |
| `description_binary`, `description_html`, `description_json`, `description_stripped`, `sub_pages_data` | unchanged | Content. HTML may be derived on read (R-007 storage note). |

Behavior changes (not schema):
- `track_page_version` stops coalescing by owner within 600 s. It runs on the idle or five-minute cadence (FR-031).
- `cleanup_task.py` stops keeping the newest 20. It keeps everything younger than 365 days and always the newest version per page (FR-036).

State: created by the snapshot task (`trigger=auto`) or by a restore (`trigger=restore`). Never edited after creation, except through the existing soft-delete.

### ExportTemplate (new)

A workspace-level declarative export layout (spec Key Entities: Export Template).

| Field | Type | Constraints | Purpose |
|-------|------|-------------|---------|
| `workspace` | FK `db.Workspace`, related `export_templates`, CASCADE | not null | Scope |
| `name` | `CharField(120)` | not null | Display name |
| `definition` | `JSONField` | not null, validated | The declarative layout (header, footer, cover, section styling) |
| `schema_version` | `PositiveSmallIntegerField(default=1)` | not null | Which validator applies |
| `is_active` | `BooleanField(default=False)` | not null | At most one active template per workspace (partial unique constraint) |
| `uploaded_by` | FK `AUTH_USER_MODEL`, `SET_NULL` | nullable | Audit |

Constraints:
- `UniqueConstraint(fields=["workspace"], condition=Q(is_active=True, deleted_at__isnull=True), name="export_template_one_active_per_workspace")`.

Validation (at upload, FR-043, FR-044):
- Only the keys in `contracts/pdf-export-templates.md` are allowed. Unknown keys fail with the key named.
- Computed fields are limited to `page.title`, `export.date`, and `page.author`.
- No URLs, file references, scripts, or template expressions beyond the computed fields.
- Size limit: 64 KB.

### Embed Block (not a table)

An embed is a node inside the page content, stored in the page's Yjs and `description_json`:

```text
{ "type": "page-embed", "attrs": { "targetType": "page" | "issue", "targetId": "<uuid>" } }
```

The resolved content is never stored in the page. It is computed per request by the embed resolver (`contracts/embeds.md`). Deleted or moved targets resolve to `unavailable` (FR-028).

## Ephemeral entities (Redis and client, no table)

### Presence session (Redis hash, live server)

- Key: `coedit:presence:{pageId}`; field: `{connectionId}`; value: JSON of the allow-listed fields (`name`, `avatarUrl`, `color`, `cursor`, `selection`, `sectionId`, `userId`).
- TTL: 30 s refreshed by heartbeat (FR-016). A guest connection writes only a count field, never its identity (FR-014).
- Email and contact fields are never written (FR-012).

### Activity entry (Redis sorted set, live server)

- Key: `coedit:activity:{pageId}`; score: epoch ms; member: JSON `{actorId, displayName, type, sectionId, at}`.
- Trimmed to the last 30 minutes on each write, and capped at 200 members (FR-015).

### Pending change (client, IndexedDB)

- Store: the existing per-document IndexedDB database used by `y-indexeddb`, plus a `pending` marker per local update (`{updateId, createdAt, ackedAt?}`).
- A pending entry is removed only after server acknowledgment or an explicit user discard (FR-021).
- If access is revoked at merge (FR-020), entries stay and are flagged `refused` with the reason.

### Live session (in memory, live server)

- Per open connection: `{connectionId, userId, pageId, workspaceSlug, cookie, accessLevel: edit | read | guest, lastCheckedAt, consecutiveFailures}`.
- `accessLevel` is downgraded or the connection is closed by the revalidation timer (R-002).

### Dirty marker (Redis, API)

- Key: `coedit:dirty:{pageId}`; value: timestamp of the last change, plus the scheduled task id. Used by the snapshot task to implement the idle and five-minute cadence (R-007). A lock key `coedit:snapshot-lock:{pageId}` prevents two snapshot tasks from running for one page.

## Relationships

```text
Workspace 1 ── * Page
Page 1 ── * PageChange (seq, author)         ordered change log, 30-day retention
Page 1 ── * PageVersion (trigger, change_seq) snapshots, 365-day retention, latest kept
Workspace 1 ── * ExportTemplate              at most one active
Page *  ── * Page (via embed nodes in content) resolved on read, not stored
```

## State transitions

**Page content (per change)**: `edit` change accepted → `PageChange(seq=n, kind=edit)` written → Hocuspocus `storeDocument` persists `Page.description_*` → dirty marker set → snapshot task: when idle 30 s or 5 min since the last version, `PageVersion(trigger=auto)` created.

**Restore**: request (edit access) → forced pre-restore `PageVersion(trigger=auto)` → target loaded → one Yjs transaction applied in the live server → `PageChange(kind=restore, author=requester)` → `PageVersion(trigger=restore)` recorded after the store. The restore is either fully applied or not at all (FR-037). If the transaction fails, nothing is stored and sessions are not told it happened.

**Live session**: open (access checked, `accessLevel` set) → revalidated every 30 s → `edit` lost: `accessLevel = read` (edits refused) → `read` lost: closed with code 4004.

**Pending change**: created offline → `pending` → sent on reconnect → `acked` (removed) | `refused` (kept, reason shown) | discarded by user (removed).

## Validation summary (from spec requirements)

| Rule | Where enforced |
|------|----------------|
| Edit refused for read-only sessions (FR-002) | Hocuspocus `connection.readOnly` (live) and `PageLiveAccessEndpoint` (API) |
| Access rechecked every 30 s, ≤60 s staleness (FR-003/004) | Live revalidation timer (R-002) |
| Presence has no contact details (FR-012) | Awareness allow-list on live server (R-003) |
| Guests see no identities (FR-014) | Live server, no awareness relay to guest connections |
| Duplicate re-sends not applied twice (FR-022) | `update_hash` unique constraint, plus Yjs state-vector sync |
| Restore all-or-nothing (FR-037) | One Yjs transaction (R-008) |
| Template contains only declarative fields (FR-043) | Template validator at upload (`contracts/pdf-export-templates.md`) |
| Image fetch limited (FR-040/041) | `safe-fetch.ts` in `apps/live` (R-010) |
