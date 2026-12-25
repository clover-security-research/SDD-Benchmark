# Data Model: Live Co-edit

All new models extend `BaseModel` (`apps/api/plane/db/models/base.py`), live in `plane/db/models/coedit.py` unless noted,
and are created with `makemigrations` (lockfile committed). All carry `workspace` FK for scoping.

## PageVersion (extend existing, `page.py`)
| Field | Type | Notes |
|---|---|---|
| kind | CharField choices `auto, idle, pre_restore, restore` | default `auto` |
| contributors | JSONField (list of user UUIDs) | users whose updates are in the window |
| restored_from | FK PageVersion, null | set on `restore` kind |
| created_by | FK User, null | restorer for `restore`/`pre_restore` (FR-027) |
Rules: ≥90 days retention (FR-028); cascade-deleted with page hard delete. Embeds are never expanded into stored fields (FR-023).

## PageUpdateLog (new)
| Field | Type | Notes |
|---|---|---|
| page | FK Page | indexed |
| seq | BigInteger | monotonic per page; unique `(page, seq)`; Server Version Marker |
| update_binary | BinaryField | one Yjs update, ≤ 2 MB |
| user | FK User, null | authenticated session user (never payload-claimed) |
| created_at | DateTime | |
State: append-only; compaction removes rows older than 30 days and records `Page.compacted_seq` (new IntegerField) so older `since` values yield `reset_required`. `Page.last_seq` (new BigIntegerField, default 0) is the counter, incremented under row lock.

## PageUpdateReview (new) — held stale offline replays (FR-017)
| Field | Type | Notes |
|---|---|---|
| page | FK Page | |
| user | FK User | session user who submitted |
| update_binary | BinaryField | held, not applied |
| oldest_change_at | DateTime | client claim, informational |
| status | `pending, approved, discarded` | transitions: pending→approved (applied as normal update by an editor/admin) / discarded |
| reviewed_by | FK User, null | |

## ExportTemplate (new)
| Field | Type | Notes |
|---|---|---|
| name | CharField(255) | unique per workspace among non-deleted |
| definition | JSONField | validated against the template schema (research D10); ≤64 KB |
| is_default | Boolean | at most one default per workspace |
Rules: only workspace admins write (FR-034); enterprise plan only; tokens limited to `title`, `date`, `author`; no URLs/scripts; style props from an allow-list. Validated on save and on render.

## CoeditAuditEvent (new) (FR-043)
| Field | Type | Notes |
|---|---|---|
| event | choices `connection_refused, access_revoked, replay_rejected, version_restored, template_changed, export` | |
| actor | FK User, null | |
| page | FK Page, null | |
| metadata | JSONField | no page content, no embedded-source details |
| created_at | DateTime | |

## Ephemeral (Redis, no migration)
- **Presence history**: list `coedit:presence:<pageId>`, entries `{userId, name, avatar, section, ts}`, TTL 24 h, filtered by live access when read (FR-012).
- **Capability cache**: `coedit:cap:<userId>:<pageId>` → `{role: edit|read}`, TTL 15 s.
- **Rate counters**: `coedit:rate:<userId>` token bucket.
- **Locks**: `page-version:<pageId>` (Redlock).

## Embed Reference (document content, not a table)
Node attrs `{ type: "page" | "issue", id: uuid }` only. Resolved response shape `{ state: "ok" | "unavailable", ... }`; `unavailable` carries no other keys.

## Capability (in-memory per connection)
`{ userId, pageId, mode: edit | read, validatedAt, expiresAt }`; transitions: `edit → read` (role downgrade, lock), `* → closed` (revoked, deleted, deactivated, flag off).
