# Data Model: Live Co-edit

**Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

Models live in `apps/api/plane/db/models/`. Unless noted they extend `BaseModel` (UUID key, audit fields, soft delete). Migrations are generated per phase with `makemigrations` and commit `migrations_lockfile.txt`.

## PostgreSQL

### Page (existing, changed)

| Field | Type | Rules |
|---|---|---|
| `description_seq` | BigInteger, default 0 | Log position contained in `description_binary`. Written only together with it. Not exposed in serializers |

`PageDuplicateEndpoint` resets it to 0 on the copy.

Views that change one property (`lock`, `unlock`, `access`, page `PATCH`) must save with `update_fields`.

### PageCollabState (new, phase 1)

One row per page opened in co-edit mode.

| Field | Type | Rules |
|---|---|---|
| `page` | OneToOne → Page, cascade | |
| `workspace` | FK → Workspace | |
| `head_seq` | BigInteger | Last committed change. Only increases |
| `floor_seq` | BigInteger | Catch-up from below this needs a full state |
| `last_version_seq` | BigInteger | Position of the newest version |
| `first_unversioned_at` | DateTime, null | First change after the newest version |
| `last_change_at` | DateTime, null | |
| `size_bytes` | Integer | Encoded size at last snapshot |
| `fence_token` | UUID, null | Set while a restore is in progress |
| `fence_expires_at` | DateTime, null | At most 5 s ahead |

Invariants: `floor_seq ≤ head_seq`, `Page.description_seq ≤ head_seq`, `last_version_seq ≤ head_seq`.

**Bootstrap**: on first open the live server converts HTML to Yjs if needed, adds the title, and submits the result. The API accepts it only if no row exists, then sets head, floor and `description_seq` to 1. A losing server reloads. This stops two servers from creating different initial documents.

**Write outside the log** (legacy editor while the switch is off): if a row exists, `head_seq` increases by one, and `floor_seq` and `description_seq` are set to it.

### PageUpdate (new, phase 1)

Append-only. Plain `models.Model` with `BigAutoField`, no soft delete, because of row volume.

| Field | Type | Rules |
|---|---|---|
| `page` | FK → Page, cascade, `related_name="+"` | Hidden so that `soft_delete_related_objects` does not load every row. Permanent deletion still cascades |
| `seq` | BigInteger | Unique with `page`, no gaps at commit |
| `update` | Binary | Yjs update, ≤ 2 MiB |
| `submitted_by` | FK → User, set null | From the verified session |
| `source` | `live`, `offline`, `restore` | |
| `received_at` | DateTime | Server time |
| `idempotency_key` | Char(80), null | Unique with `page` when set. Used by offline parts |

Pruned daily: rows older than `COEDIT_CHANGE_LOG_RETENTION_DAYS` (7) **and** at or below both `Page.description_seq` and `last_version_seq`. `floor_seq` is raised in the same transaction.

### PageSyncCheckpoint (new, phase 3)

| Field | Type | Rules |
|---|---|---|
| `page`, `user` | FK, cascade | |
| `device_id` | UUID | Random per account per browser profile |
| `last_synced_at` | DateTime | Server time |
| `last_synced_seq` | BigInteger | |

Unique on `(page, user, device_id)`. Written with the access refresh for connections that have completed sync. Not written while a review is outstanding. Rows older than 180 days are pruned; a missing row leads to review, which is safe.

### PageVersion (existing, changed in phase 5)

| Field | Type | Rules |
|---|---|---|
| `seq` | BigInteger, null | Null marks a legacy version |
| `reason` | `legacy`, `periodic`, `idle`, `pre_restore`, `restore` | Default `legacy` |
| `contributor_ids` | Array of UUID | Distinct `submitted_by` between the previous version and this one |
| `restored_from` | FK → PageVersion, set null | Set for `restore` |
| `title` | Text, blank | For display |

`owned_by` holds the last contributor, or the restorer. No version is created when `seq` would equal `last_version_seq`, except `restore`.

Retention for rows with `seq`: all for `PAGE_VERSION_RETENTION_DAYS` (30), then the last per UTC day until `PAGE_VERSION_DAILY_RETENTION_DAYS` (180). Legacy rows keep the 20-per-page rule.

### PageExportTemplate (new, phase 6)

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace, cascade | |
| `name` | Char(255) | Unique per workspace among active rows |
| `schema_version` | SmallInteger | |
| `layout` | JSON | See [export-template.md](./contracts/export-template.md) |

### PageExport (new, phase 6)

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK, cascade | |
| `page` | FK, cascade, null | Null only for template previews |
| `audience` | `user`, `public` | Required, no default |
| `requested_by` | FK → User, null | Required when audience is `user` |
| `origin` | `app`, `portal`, `vault` | |
| `template` | FK → PageExportTemplate, set null | Same workspace |
| `options` | JSON | Page size and orientation |
| `status` | see below | |
| `error_code` | Char(50), blank | Stable code, no content |
| `omitted` | JSON list | `{kind, position, reason_code}`. Never an address or title |
| `asset_key` | Text, blank | Random storage key |
| `size_bytes`, `expires_at` | | |

```text
queued → processing → completed → expired
   └─────────┴──────→ failed
```

A job is `failed` with `ACCESS_LOST` if the final access check fails, and its file is never stored. Expired files are deleted hourly. Deleting a page deletes its files at once.

### PageAuditLog (new, phase 1)

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace, cascade | |
| `page_id` | UUID, null | Not a foreign key, so the record outlives the page |
| `actor` | FK → User, set null | |
| `action` | `version.restored`, `export.created`, `export.failed`, `export.downloaded`, `template.created`, `template.updated`, `template.deleted`, `resync.accepted`, `resync.refused`, `session.revoked` | |
| `metadata` | JSON | Allowlisted per action: ids, counts, sequence numbers, reason codes |
| `created_at` | DateTime | |

Written in the same transaction as the action where there is one.

## Redis (temporary)

| Key | Content | Lifetime |
|---|---|---|
| `coedit:conn:{pageId}`, `coedit:conn:user:{userId}` | Connection ids by expiry time, for limits | 60 s, renewed |
| `coedit:activity:{pageId}` | User ids by last activity | 10 min |
| `coedit:visitors:{pageId}` | Random visitor tokens | 60 s |
| `coedit:embed-subs:{kind}:{id}` | Servers with subscribers | 60 s, renewed |
| `coedit:catchup:{pageId}:{userId}` | Prepared catch-up answer, with its `since` and `head`. A new one replaces the old one | 10 min |
| `coedit:nonce:{nonce}` | Used service-call nonces | 120 s |
| `coedit:control` (channel) | Control events, see [internal-api.md](./contracts/internal-api.md) | – |

## Live server memory

**Session** (per connection): connection id, socket id, page id, workspace id, user (id, name, avatar), session reference, device id, access level, `checked_at`, `access_reason`, initial sync state, Yjs client ids.

```text
connecting → active(edit) ⇄ active(view)
     │            │ access lost, or lease older than 60 s
     └→ refused   └→ closed
```

- `view` with a reason of `locked` or `archived` returns to `edit` when the state is lifted.
- `checked_at` is the time the successful check was *sent*.
- `checked_at + 60 s` is enforced by a local timer, whether or not the API is reachable.

**Document**: Yjs document, applied position, write queue, last snapshot position, size estimate.

## Browser storage

Database `plane-coedit:{userId}`:

| Store | Key | Content |
|---|---|---|
| `pages` | page id | Acknowledged state, sequence number, title, workspace slug, project id, last opened |
| `pending` | (page id, counter) | One local update, device time (display only) |
| `recovery` | id | Page id, reason, own text or full copy, created at |
| `meta` | name | `device_id`, store version |

`localStorage["plane-coedit:active-account"]` names the account shown when starting offline. It is cleared on sign-out.

Rules:
- A pending row is deleted only when the provider reports no unacknowledged changes, and only up to the last row that existed then.
- A page entry is removed on loss of access, after own unsynced text is moved to `recovery`.
- Reaching the browser's quota surfaces at once as status `storage_failed`.

## Sync status shown to the user

| Status | Condition |
|---|---|
| `saved` | Connected, no unacknowledged changes |
| `saving` | Connected, unacknowledged changes |
| `local` | Not connected, pending changes stored on this device |
| `failed` | Refused, or the device could not store the change |
| `read_only` | View access, locked or archived |

## Page access

| Result | Condition (existing rules) |
|---|---|
| none | Anonymous or inactive user, no active project membership through a linked, active and unarchived project, private page owned by someone else, guest on another's page without `guest_view_all_features`, deleted page |
| view | Guest on a visible page they do not own |
| edit | Project member or admin, or the page owner |

Lock and archive reduce `edit` to `view` for content changes. History and template rights: history needs `edit` before that reduction, so a locked page's history can be read but not restored.
