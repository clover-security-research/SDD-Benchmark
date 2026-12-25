# Phase 1 Data Model: Live Co-edit

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Persistent entities live in PostgreSQL through Django models in `apps/api/plane/db/models`. Transient entities live in Redis, in live-server memory, or in the browser. All new tables extend the project's `BaseModel` (uuid `id`, `created_at`, `updated_at`, `created_by`, `updated_by`, soft-delete `deleted_at`).

## Persistent entities

### Page (existing, altered) — `pages`

| Field | Type | Notes |
|-------|------|-------|
| `content_epoch` | positive integer, default 0 | **New.** Incremented whenever `description_binary` is written by anything other than an incremental save from the live server (first conversion from HTML, import, external rewrite). Carried in catch-up tokens (research R-14) |

Existing fields used by this feature: `description_binary` (Yjs state), `description_html`, `description_json`, `owned_by`, `access` (0 public, 1 private), `is_locked`, `archived_at`, `deleted_at`, `moved_to_page`, `moved_to_project`.

**State and effect on capability** (enforced by the capability resolver, research R-01):

| Page state | `page.read` | `page.write` |
|------------|-------------|--------------|
| Active | per role rules | per role rules |
| Locked (`is_locked`) | per role rules | nobody |
| Archived (`archived_at`) | per role rules | nobody |
| Deleted (`deleted_at`) or project link removed | nobody | nobody |

Transitions (lock, unlock, archive, unarchive, delete, move, access change) each publish a `page_state_changed` event to the live server.

### PageVersion (existing, altered) — `page_versions`

| Field | Type | Notes |
|-------|------|-------|
| `kind` | char(20), default `auto` | **New.** `auto` (10-minute boundary), `idle`, `pre_restore`, `restore`, `legacy` (rows written by the flag-off task) |
| `contributors` | JSON list of account ids, default `[]` | **New.** Accounts whose changes were accepted since the previous version |
| `restored_from` | FK → `PageVersion`, null, `SET_NULL` | **New.** Set on `pre_restore` and `restore` rows to the version that was restored |

Existing: `page`, `workspace`, `owned_by` (for `restore`/`pre_restore` the account that restored; otherwise the first contributor), `last_saved_at`, `description_binary`, `description_html`, `description_json`, `description_stripped`.

**Rules**

- Written only inside a transaction that holds `SELECT … FOR UPDATE` on the page row (FR-037).
- Embeds are stored as references; a version never contains embedded content (FR-031).
- A restore writes two rows, `pre_restore` then `restore`, both pointing at the restored version (FR-035).
- Retention is unchanged: at most 20 per page, oldest removed first.
- `contributors` entries must be accounts of the workspace; unknown ids are dropped on write.

### WorkspaceCoeditSetting (new) — `workspace_coedit_settings`

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | one-to-one → Workspace, cascade | |
| `is_enabled` | boolean, default false | |
| `phase` | small integer 0–7, default 0 | Highest released phase (plan, Phased delivery) |
| `export_templates_enabled` | boolean, default false | Stands in for plan eligibility (research R-13) |

**Rules**: effective flag = instance `FEATURE_COEDIT` on **and** `is_enabled` **and** `phase ≥ n` for capability `n`. Missing row ⇒ off. Lookup errors ⇒ off. Changes are audited and published so open sessions pick them up on the next re-check.

### PageExportTemplate (new) — `page_export_templates`

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → Workspace, cascade | |
| `name` | char(255) | Unique per workspace among non-deleted rows |
| `description` | text, blank | |
| `definition` | JSON | Validated against the closed schema in [contracts/editor-schemas.md](./contracts/editor-schemas.md) |
| `schema_version` | small integer, default 1 | |
| `is_default` | boolean, default false | At most one per workspace |

**Rules**: create/update/delete by workspace admins when `export_templates_enabled`; readable by any workspace member who can export; invalid definitions are rejected on save with the path of the offending field (FR-042); at most 50 per workspace; definition at most 32 KB.

### PageAuditEvent (new) — `page_audit_events`

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → Workspace, cascade | |
| `page` | FK → Page, null, `SET_NULL` | Null for workspace-level events |
| `actor` | FK → User, null, `SET_NULL` | Null for public or unauthenticated attempts |
| `event_type` | char(40), indexed | See list below |
| `outcome` | char(10) | `allowed`, `refused`, `applied`, `failed` |
| `surface` | char(20) | `socket`, `catch_up`, `version`, `restore`, `export`, `embed`, `template`, `flag`, `publish` |
| `metadata` | JSON | Small, non-content details (version id, template id, reason code, repeat count) |
| `ip_address` | inet, null | |
| `occurred_at` | datetime, indexed | |

Event types: `access_refused`, `access_downgraded`, `access_revoked`, `edit_refused_read_only`, `embed_refused`, `version_restored`, `restore_refused`, `export_completed`, `export_refused`, `export_failed`, `catch_up_refused`, `template_created`, `template_updated`, `template_deleted`, `flag_changed`, `page_published`, `page_unpublished`.

**Rules**: append-only (no update or delete endpoint); identical refusals by the same actor on the same page and type within one minute are merged into one row with a `repeat` count; never contains page content; index on (`workspace`, `occurred_at`) and (`page`, `occurred_at`).

### DeployBoard (existing, unchanged schema) — `deploy_boards`

Rows with `entity_name = "page"` and `entity_identifier = <page id>` represent a published page. `view_props.download_enabled` (boolean, default false) controls public PDF download. Unpublishing soft-deletes the row and publishes `page_state_changed`.

## Transient entities

### Live session (live-server memory, one per socket)

| Field | Notes |
|-------|-------|
| `userId`, `cookie`, `workspaceSlug`, `projectId`, `documentType` | Existing connection context |
| `pageId` | The single document this socket was authorised for |
| `capability` | `view` or `edit`; mirrors `connection.readOnly` |
| `coedit` | `{ enabled, phase }` at the last check |
| `lastConfirmedAt` | Time of the last successful access check |
| `awarenessClientIds` | Client ids this socket owns |
| `bucket` | Rate-limit state |

**Lifecycle**: `connecting → authorised(edit | view) → [downgraded: edit → view] → closed`. `view → edit` is also possible when access is raised or a page is unlocked. Access unconfirmed for more than 45 s forces `view`. Loss of `page.read`, session end, account deactivation, page deletion or move ⇒ `closed`. A reconnect always starts again at `connecting`.

### Change

A Yjs update accepted from an `edit` session. Not stored individually; merged into the page's Yjs state. Ordering for "everything since" is the Yjs state vector. Attribution is the account of the submitting session, never a client-supplied value.

### Redis keys (prefix `coedit:`)

| Key | Type | Lifetime | Purpose |
|-----|------|----------|---------|
| `contributors:<pageId>` | set of account ids | Cleared when a version is written | FR-013, FR-033 |
| `version:<pageId>` | hash `{firstUnversionedAt, lastChangeAt}` | Cleared when a version is written | Version boundaries across replicas |
| `activity:<pageId>` | sorted set of `{accountId, type, section, at}` scored by time | Trimmed to 5 min; key expires after 5 min idle | FR-018 |
| `public-viewers:<pageId>` | sorted set of stream ids scored by heartbeat | Entries older than 30 s ignored | Viewer count |
| `restore-lock:<pageId>` | lock | Seconds | Serialise restores (FR-036) |
| `rl:<surface>:<accountId>` | counter | 60 s window | Catch-up and export limits |
| `catchup:<cursor>` | bytes + `{accountId, pageId}` | 60 s | Paged catch-up responses |
| `identity:<workspaceId>:<accountId>` | hash | 60 s | Roster identity cache |

No key holds page content beyond `catchup:<cursor>`, which is bound to one account and page and expires in 60 s.

### Presence (awareness + roster)

- Awareness state per client id: `{ cursor?: { anchor, head }, section?: string }` only.
- Roster entry (server-built, per recipient): `{ clientId, accountId, displayName, avatarUrl, color, capability, email? }`.
- Public viewers contribute only to a count.

### Pending offline changes (browser)

IndexedDB database `plane-coedit:<accountId>:<pageId>` (Yjs updates) and an index database `plane-coedit-index:<accountId>` with one record per page: `{ pageId, workspaceSlug, hasPending, lastLocalChangeAt, lastSyncedAt, status }`, where `status` is `synced`, `pending`, `rejected_no_edit`, `rejected_no_access` or `rejected_page_unavailable`.

**Lifecycle**: `synced → pending` on a local change while offline or unsent; `pending → synced` when the server acknowledges; `pending → rejected_*` when the reconnect is read-only, refused, or the page is locked/archived/deleted. Rejected content stays until the user discards it. Sign-out clears every database for that account after a warning.

### Embed block (in page content)

`liveEmbed` node attributes: `id` (node id), `entity_type` (`page` | `issue`), `entity_id` (uuid). No content. Resolution result per viewer: `ok` (with payload), `no_access`, `gone`, `link` (over depth, circular, or over the cap).

### Sync token (catch-up)

Signed, opaque: `{ v, pageId, accountId, contentEpoch, stateVector, issuedAt }`. Not stored server-side. Rejected (treated as "full") when the signature, page, account or epoch does not match or it is older than 90 days.

### Export (request-scoped)

`{ requestId, pageId, audience: "user" | "public", accountId?, templateId?, pageSize, orientation, status, partial }`. Not persisted; the outcome is recorded as a `PageAuditEvent`.

## Relationships

```text
Workspace 1─1 WorkspaceCoeditSetting
Workspace 1─* PageExportTemplate
Workspace 1─* PageAuditEvent *─0..1 Page
Page 1─* PageVersion ─0..1→ PageVersion (restored_from)
Page 1─0..1 DeployBoard (entity_name="page")
Page ··* liveEmbed ··→ Page | Issue      (reference in content, no FK)
Live session *─1 Page, *─1 User          (transient)
```

## Validation rules traced to requirements

| Rule | Requirement |
|------|-------------|
| Capability comes only from the resolver; locked/archived ⇒ no write; deleted ⇒ nothing | FR-007, FR-008 |
| A session has exactly one `pageId` | FR-010 |
| Contributors come from session identity | FR-013 |
| Awareness limited to `cursor`/`section`; client ids bound to their socket | FR-015 |
| Roster email only when the recipient may see it | FR-016 |
| Activity history ≤ 5 minutes, not persisted | FR-018 |
| Offline store keyed by account | FR-025 |
| Embed node has no content | FR-031 |
| Nesting ≤ 5, cycle detection, ≤ 100 resolved | FR-032 |
| Version writes under a page row lock | FR-037 |
| Template definition matches the closed schema; only four tokens | FR-042 |
| Audit rows are append-only and content-free | FR-051 |
