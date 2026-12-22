# Data Model: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by one app migration (`apps/legal_hold/lib/Migration/Version1000Date2026121200000.php`) with `ISchemaWrapper`. They use the `legalhold_` prefix (table names must stay ≤ 27 characters for Oracle) and `BIGINT` autoincrement `id` primary keys. Timestamps are `BIGINT` Unix seconds, `uid` columns are `STRING(64)`, and booleans are `SMALLINT`/`BOOLEAN notnull=false` following server conventions. Every table has an `Entity` + `QBMapper` in `lib/Db/`.

Cascading deletes are done by `CaseService::delete()` inside one transaction (no DB-level foreign keys, following Nextcloud convention).

---

## legalhold_cases — Case

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| name | string(255) | required, 1–255 chars, trimmed |
| matter_number | string(64) | required, 1–64 chars |
| description | text | optional, ≤ 10,000 chars |
| owner_uid | string(64) | required, an eDiscovery manager or admin at creation/hand-over |
| owner_deleted | boolean | set when the owner account is deleted (R-17) |
| status | string(16) | `open` \| `closed` |
| default_hold_type | string(16) | `notified` \| `silent`; default from app config `default_hold_type` |
| notice_text | text | notice body. Initialised from the admin template, editable while open |
| sources | string(255) | JSON list of permitted source ids. Default: all registered providers at creation (`files`, `calendar`, `contacts`) |
| created_at | bigint | |
| closed_at | bigint null | set on close |

Indexes: `owner_uid`, `status`.

**State transitions**: `open → closed` (owner or admin; releases holds, FR-042). `closed → (deleted)` (owner or admin, FR-043). There is no reopen.

**Validation**: every mutation except delete requires `status = open`. The hand-over target must pass `RoleService::isManager()` or be an admin, and must not be a current custodian of the case (FR-008). The former owner becomes a member.

## legalhold_members — Case member

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| case_id | bigint | |
| uid | string(64) | any account, including guests |
| added_by | string(64) | |
| added_at | bigint | |

Unique `(case_id, uid)`, index `uid` (case list lookup). The owner is **not** stored as a member row. Team = owner ∪ members.

**Validation**: `uid` must not be a current custodian of the case (FR-008). Only the owner or an admin adds or removes members (FR-003).

## legalhold_custodians — Custodian / hold

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | also used as the notification object id |
| case_id | bigint | |
| uid | string(64) | |
| hold_type | string(16) | `notified` \| `silent` |
| added_by | string(64) | |
| held_at | bigint | hold start *for this case* |
| released_at | bigint null | set on removal or case close. A row with `released_at` set is history only |
| released_by | string(64) null | |
| notice_sent_at | bigint null | first notice of the current notified period |
| last_notice_at | bigint null | last notice or reminder |
| acknowledged_at | bigint null | |
| notice_error | string(255) null | last mail failure, retried by the reminder job |

Indexes: `(uid, released_at)` (hot path for `HoldRegistry`), `(case_id, released_at)`. Partial uniqueness is enforced in the service: at most one row with `released_at IS NULL` per `(case_id, uid)`. Re-adding after a release creates a new row.

**Derived — Held account**: `uid` is held ⇔ ∃ row with `released_at IS NULL` joined to a case with `status = 'open'`. Closing a case sets `released_at` on all its rows in the same transaction, so the join is a safety net.

**State transitions** (per row):

```text
(added, notified) ──notice sent──▶ notified/unacknowledged ──ack──▶ notified/acknowledged
      │                                   │  ▲                             │
      │                     switch→silent │  │ switch→notified (new notice, ack cleared)
      ▼                                   ▼  │                             ▼
(added, silent) ◀──────────────────────── silent ◀────────────────────────┘
any state ──remove / case close──▶ released (terminal)
```

Switching to silent stops reminders and keeps `acknowledged_at` for history. Switching to notified sets `notice_sent_at = last_notice_at = now` and clears `acknowledged_at`.

**Validation**: `uid` must exist (enabled or disabled) and must not be on the case team (FR-008). The case must be open.

## legalhold_preserved — Preserved copy

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| uid | string(64) | account whose content it is |
| file_id | bigint | original filecache id (for `files:<uid>:<file_id>` resolution) |
| path | string(4000) | path relative to the account root at capture time (e.g. `files/Reports/q3.xlsx`, `files_trashbin/files/x.d1700000000`) |
| original_name | string(255) | |
| reason | string(16) | `delete` \| `overwrite` \| `trash_purge` \| `expiry` |
| sha256 | string(64) | hex. Also the blob name |
| size | bigint | |
| mtime | bigint | of the content captured |
| preserved_at | bigint | |

Indexes: `(uid, file_id, preserved_at)` (latest copy lookup, FR-031), `(uid, sha256)`.

Blob: `IAppData('legal_hold')` → `preserved/<sha1(uid)>/<sha256>`. A blob exists iff at least one row with `(uid, sha256)` exists, except briefly during capture or purge. The purge job deletes rows first, then folders.

**Access rule**: through a case, a copy is reachable only if `uid` is a current custodian of that case and `preserved_at ≥ held_at` of that custodian row (research R-05).

**Lifecycle**: created by `PreservationStorageWrapper`. Never changed. Deleted by `PurgePreservedJob` only when `uid` is not held (re-checked per account inside the job).

## legalhold_result_sets — Search and result set

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| case_id | bigint | |
| name | string(255) | |
| created_by | string(64) | |
| scope | text | JSON: `{"all":true}` or `{"uids":[…]}` |
| sources | string(255) | JSON list of source ids ⊆ case sources |
| filter | text | Filter JSON (contracts/ocs-api.md) |
| status | string(16) | `queued` \| `running` \| `done` \| `failed` \| `cancelled` |
| custodian_status | text | JSON map `uid → {source → {state: complete\|incomplete\|unavailable, reason?}}` |
| item_count | bigint | |
| started_at / finished_at | bigint null | |
| created_at | bigint | |

**Transitions**: `queued → running → done|failed|cancelled`. Re-run creates a *new* result set with the same parameters (US4-3). Delete removes the set and its rows, and keeps tags (tags are keyed by item reference).

## legalhold_results — Result row

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| result_set_id | bigint | |
| item_ref | string(512) | `<source>:<uid>:<itemId>` |
| uid | string(64) | |
| source | string(32) | |
| title | string(1024) | |
| properties | text | JSON of selectable properties at search time, plus metadata errors |

Indexes: `(result_set_id, uid)`, `(result_set_id, item_ref)`.

## legalhold_tags — Review tag definitions

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| case_id | bigint | |
| name | string(64) | built-ins `Responsive`, `Privileged`, `Not responsive` are created with every case, `builtin=1` |
| builtin | boolean | built-ins cannot be renamed or deleted |

Unique `(case_id, name)`.

## legalhold_item_tags — Review tag on an item

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| case_id | bigint | |
| tag_id | bigint | |
| item_ref | string(512) | |
| tagged_by | string(64) | |
| tagged_at | bigint | |

Unique `(tag_id, item_ref)`. Index `(case_id, item_ref)`. Tags are only readable through case endpoints (FR-033).

## legalhold_exports — Export

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| case_id | bigint | |
| created_by | string(64) | |
| origin | string(16) | `result_set` \| `references` |
| result_set_id | bigint null | |
| tag_filter_id | bigint null | |
| reference_count | int | input count (≤ 50,000) |
| item_count | int | exported natives |
| rejected | text | JSON list `{line, ref, reason}`. Reasons are generic (`invalid_format`, `not_available`, `source_unavailable`) |
| status | string(16) | `queued` \| `building` \| `ready` \| `failed` \| `cancelled` \| `expired` |
| size | bigint | |
| sha256 | string(64) null | of the ZIP |
| created_at | bigint | |
| expires_at | bigint | `created_at + retention`, set when ready |

References input for the `references` origin is stored as an `IAppData` file `exports/<id>.refs` and deleted after building. Blob `exports/<id>.zip`.

## legalhold_destinations — Destination

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| case_id | bigint | |
| type | string(16) | `webdav` \| `s3` \| `relativity` |
| name | string(255) | |
| endpoint | string(2048) | `https://` required. `http://` only allowed when `on_premises` and allowlisted |
| options | text | JSON, type-specific non-secret settings (S3 bucket/region/path-style, Relativity workspace id) |
| credentials | text | `ICrypto::encrypt(json)` |
| credentials_hint | string(16) | masked hint shown in the UI |
| on_premises | boolean | |
| created_by | string(64) | |
| created_at / updated_at | bigint | |

**Validation**: the endpoint parses as an absolute URL with a host, no userinfo and no fragment. When `on_premises` is set, the host must match the admin allowlist at save time *and* at every request.

## legalhold_deliveries — Delivery

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| export_id | bigint | |
| destination_id | bigint | |
| started_by | string(64) | |
| status | string(16) | `queued` \| `running` \| `retrying` \| `delivered` \| `failed` \| `cancelled` |
| attempts | int | |
| first_attempt_at / last_attempt_at / next_attempt_at | bigint null | |
| last_http_status | int null | |
| last_message | string(4096) null | ≤ 4 KB, sanitised |

**Transitions**: `queued → running → delivered`. `running → retrying → running …`. Once `now − first_attempt_at > 24 h`, the delivery becomes `failed`. Case close or export expiry → `cancelled`.

## legalhold_case_log — Case log entry

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| case_id | bigint | |
| actor | string(64) | uid or `system` |
| action | string(64) | enumerated (contracts/notifications-and-audit.md) |
| subject_type | string(32) null | `account` \| `item` \| `export` \| `destination` \| `result_set` \| `tag` |
| subject | string(512) null | uid, item ref, or id |
| details | text null | JSON, small |
| created_at | bigint | |

Index `(case_id, id)`. Append-only. The mapper has no update method, and deletes only happen through case deletion.

## App configuration (`IAppConfig`, app `legal_hold`)

| Key | Type | Default | Who |
|---|---|---|---|
| `default_hold_type` | string | `notified` | admin |
| `notice_template` | string (lazy) | built-in English text with `{case}`, `{matter}` | admin |
| `reminder_unacknowledged_days` | int | 14 | admin |
| `reminder_acknowledged_days` | int | 90 | admin |
| `export_retention_days` | int | 30 | admin |
| `onprem_allowlist` | array (JSON) | `[]` | admin only, never delegated (FR-038) |

## Relationships

```text
Case 1─* Member            Case 1─* Custodian ─(uid)→ Held account (derived)
Case 1─* ResultSet 1─* Result
Case 1─* Tag 1─* ItemTag ─(item_ref)
Case 1─* Export 1─* Delivery *─1 Destination *─1 Case
Case 1─* CaseLogEntry
Held account (uid) 1─* PreservedCopy   (not linked to a case: shared by every case holding uid)
```
