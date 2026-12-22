# Data Model: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by migrations in `apps/legal_hold/lib/Migration/`. Each table has a `QBMapper` and an `Entity` in `apps/legal_hold/lib/Db/`. Names respect the Oracle limits: table ≤ 27 characters without prefix, column and index ≤ 30 (R22). Timestamps are Unix seconds (`Types::BIGINT`). User-ID columns (`user_id`, `owner_uid`, `added_by`, …) are `STRING(64)`, the size of `users.uid`. The bare name `uid` is avoided because it is reserved on Oracle.

## Entity overview

```text
lh_cases 1──* lh_case_members
lh_cases 1──* lh_custodians ──(derived)──> lh_held_accounts (per uid)
lh_held_accounts / uid 1──* lh_preserved  (preserved copies, independent of cases)
lh_cases 1──* lh_searches 1──* lh_search_custodians
                         1──* lh_results
lh_cases 1──* lh_tags 1──* lh_item_tags (keyed by item_ref)
lh_cases 1──* lh_exports 1──* lh_export_rejects
lh_cases 1──* lh_destinations
lh_exports *──* lh_destinations via lh_deliveries
lh_cases 1──* lh_case_log
app config: defaults, approved_onprem_hosts
```

---

## lh_cases: Case

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK, autoincrement | |
| name | STRING(255) | not null | 1–255 chars, trimmed |
| matter_number | STRING(64) | not null | free text, trimmed. Not unique, because two cases may share a matter. |
| description | TEXT | nullable | ≤ 10,000 chars |
| owner_uid | STRING(64) | not null | must be an eDiscovery manager or admin when assigned |
| status | STRING(16) | not null, default `open` | `open` \| `closed` |
| default_hold_type | STRING(16) | not null | `notified` \| `silent`; set from app config default at creation |
| notice_text | TEXT | not null | copied from app config template at creation (US8-2: existing cases keep theirs) |
| created_at | BIGINT | not null | |
| closed_at | BIGINT | nullable | set on close |

Indexes: `lh_cases_owner_idx (owner_uid)` and `lh_cases_status_idx (status)`.

**State transitions**: `open → closed` (owner or admin). `closed → (deleted)` (owner or admin; rows removed, log archived to admin audit, R16). There is no `closed → open` (spec edge case).

**Validation**: Opening a case requires an admin or an eDiscovery manager (FR-001). All write actions require `status = open` (FR-006).

## lh_case_members: Case member

| Column | Type | Constraints |
|---|---|---|
| id | BIGINT | PK |
| case_id | BIGINT | not null |
| user_id | STRING(64) | not null |
| added_by | STRING(64) | not null |
| added_at | BIGINT | not null |

Unique: `lh_cm_case_user_uniq (case_id, user_id)`. Index: `lh_cm_user_idx (user_id)`, used for the case list.

**Rules**: Any existing account, including guests, can be a member (FR-002). The owner is not stored as a member. On hand-over, the previous owner is inserted as a member and `lh_cases.owner_uid` is updated, in one transaction (US1-6).

## lh_custodians: Custodian (the hold per case and account)

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK | |
| case_id | BIGINT | not null | |
| user_id | STRING(64) | not null | may be a disabled account |
| hold_type | STRING(16) | not null | `notified` \| `silent` |
| added_by | STRING(64) | not null | |
| added_at | BIGINT | not null | the "held since" shown in *this* case's notice (FR-014) |
| notice_status | STRING(16) | not null, default `none` | `none` (silent) \| `sent` \| `not_deliverable` \| `stopped` |
| notice_sent_at | BIGINT | nullable | |
| last_reminder_at | BIGINT | nullable | |
| acknowledged_at | BIGINT | nullable | set only by the custodian themselves (FR-011) |

Unique: `lh_cust_case_user_uniq (case_id, user_id)`, so a second add is a no-op (edge case). Index: `lh_cust_user_idx (user_id)`.

**State transitions (`hold_type` / notice)**:

```text
add(notified) ──> notice_status=sent | not_deliverable
add(silent)   ──> notice_status=none
silent → notified  : send notice now → sent | not_deliverable   (US2-10)
notified → silent  : notice_status=stopped (no further reminders)
acknowledge        : acknowledged_at=now (only when hold_type=notified)
remove / case close: row deleted (remove) or case.status=closed; triggers held-account recompute
```

**Reminder due**: `hold_type = notified AND notice_status = sent AND case.status = open AND now ≥ COALESCE(last_reminder_at, notice_sent_at) + (acknowledged_at IS NULL ? unack_interval : ack_interval)`. Defaults are 14 days and 90 days (FR-012).

## lh_held_accounts: Held account (derived summary)

| Column | Type | Constraints | Notes |
|---|---|---|---|
| user_id | STRING(64) | PK | |
| held_since | BIGINT | not null | first moment of the *current* continuous hold. Admin-only; never shown in notices (FR-014). |
| preserved_bytes | BIGINT | not null, default 0 | maintained by PreservationService and shown in admin settings (US8-3) |

**Invariant**: A row exists ⇔ `EXISTS (lh_custodians c JOIN lh_cases k ON k.id = c.case_id WHERE c.user_id = :uid AND k.status = 'open')`. It is recomputed in the same transaction as every custodian or case change (R8). This table is what `HoldLookup::isHeld()` reads (R4).

Audit events `legal_hold.hold.placed` and `legal_hold.hold.released` fire on row insert and row delete.

## lh_preserved: Preserved copy

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK | also the app-data file name `preserved/<uid>/<id>` |
| user_id | STRING(64) | not null | |
| file_id | BIGINT | nullable | file-cache ID of the original, if known (for `files:<uid>:<file_id>` fallback, R12) |
| original_path | STRING(4000) | not null | path relative to the user's home, e.g. `files/Projects/a.pdf`, `files_trashbin/files/a.pdf.d1700000000` |
| original_name | STRING(255) | not null | |
| reason | STRING(16) | not null | `deletion` \| `overwrite` \| `trash_purge` \| `version_expiry` \| `moved_out` |
| mimetype | STRING(255) | not null | |
| size | BIGINT | not null | |
| sha256 | STRING(64) | not null | hex, computed while copying |
| original_mtime | BIGINT | nullable | |
| preserved_at | BIGINT | not null | |

Indexes: `lh_pres_user_idx (user_id)` and `lh_pres_user_file_idx (user_id, file_id)`.

**Rules**: Insert only, from `PreservationService`. The row is inserted after the blob is fully written and hashed. If either step fails, the blob is removed and the destructive operation fails (FR-021). Rows and blobs are deleted only by `PurgeReleasedPreservation`, for UIDs without an `lh_held_accounts` row (FR-020). Reading is allowed only through `ItemService` after `ItemAccessGuard`, or by admin storage-usage aggregation (FR-018).

## lh_searches: Search / Result set

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK | |
| case_id | BIGINT | not null | |
| name | STRING(255) | not null | |
| scope | TEXT | not null | JSON: `{"all":true}` or `{"uids":["jdoe",…]}` |
| sources | TEXT | not null | JSON list of provider IDs |
| filter_tree | TEXT | nullable | JSON filter tree ([contracts/ocs-api.md](./contracts/ocs-api.md#filter-tree)) |
| status | STRING(16) | not null | `queued` \| `running` \| `done` \| `failed` |
| created_by | STRING(64) | not null | |
| created_at | BIGINT | not null | |
| started_at / finished_at | BIGINT | nullable | |
| result_count | INTEGER | not null, default 0 | |

**State transitions**: `queued → running → done | failed`. A re-run goes `done | failed → queued` (rows cleared). Delete removes the search, `lh_search_custodians` and `lh_results`.

## lh_search_custodians: Per-custodian completeness

| Column | Type | Constraints |
|---|---|---|
| id | BIGINT | PK |
| search_id | BIGINT | not null |
| user_id | STRING(64) | not null |
| source | STRING(64) | not null |
| status | STRING(16) | `complete` \| `incomplete` \| `skipped` (no longer a custodian at run time) |
| reason | TEXT | nullable (provider message or generic) |
| result_count | INTEGER | default 0 |

Unique: `lh_sc_search_user_src_uniq (search_id, user_id, source)`. A custodian is shown as *incomplete* on the result set if any of their sources is `incomplete` (FR-025).

## lh_results: Result row

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK | |
| search_id | BIGINT | not null | |
| item_ref | STRING(512) | not null | `<source>:<uid>:<itemId>` ([contracts/item-reference.md](./contracts/item-reference.md)) |
| source | STRING(64) | not null | |
| user_id | STRING(64) | not null | |
| item_id | STRING(400) | not null | |
| title | STRING(1000) | not null | |
| metadata | TEXT | not null | JSON of `AccountScopedSearchResult::getMetadata()` plus `getMetadataErrors()` under `_errors` |

Indexes: `lh_res_search_idx (search_id, user_id)` and `lh_res_search_ref_idx (search_id, item_ref)`.

**Rules**: Rows of custodians removed later stay for history but cannot be opened or exported (spec edge case). That is enforced by `ItemAccessGuard`, not by deleting rows.

## lh_tags: Review tag definition

| Column | Type | Constraints |
|---|---|---|
| id | BIGINT | PK |
| case_id | BIGINT | not null |
| name | STRING(64) | not null |
| builtin | BOOLEAN | not null, default false |

Unique: `lh_tag_case_name_uniq (case_id, name)`. Seeded per case: `Responsive`, `Privileged`, `Not responsive` (builtin, not deletable).

## lh_item_tags: Applied review tag

| Column | Type | Constraints |
|---|---|---|
| id | BIGINT | PK |
| case_id | BIGINT | not null |
| item_ref | STRING(512) | not null |
| tag_id | BIGINT | not null |
| tagged_by | STRING(64) | not null |
| tagged_at | BIGINT | not null |

Unique: `lh_it_case_ref_tag_uniq (case_id, item_ref, tag_id)`. Index: `lh_it_case_tag_idx (case_id, tag_id)`.

**Rules**: Tags are scoped to their case (FR-032). They are written only after `ItemAccessGuard` succeeds.

## lh_exports: Export

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK | |
| case_id | BIGINT | not null | |
| origin | STRING(16) | not null | `result_set` \| `references` |
| search_id | BIGINT | nullable | when origin=result_set |
| tag_filter | TEXT | nullable | JSON list of tag IDs |
| ref_list | TEXT | nullable | newline-joined normalised refs when origin=references (≤ 50,000) |
| status | STRING(16) | not null | `queued` \| `building` \| `ready` \| `failed` \| `expired` |
| item_count | INTEGER | default 0 | |
| rejected_count | INTEGER | default 0 | |
| size | BIGINT | nullable | ZIP size |
| sha256 | STRING(64) | nullable | ZIP checksum |
| created_by | STRING(64) | not null | |
| created_at | BIGINT | not null | |
| expires_at | BIGINT | not null | created_at + retention days (default 30) |
| error | TEXT | nullable | |

**State transitions**: `queued → building → ready | failed`, then `ready → expired`. On expiry the file is deleted and the change is logged (US5-4).

## lh_export_rejects: Rejected reference

| Column | Type | Constraints |
|---|---|---|
| id | BIGINT | PK |
| export_id | BIGINT | not null |
| line | INTEGER | nullable (input line number) |
| item_ref | STRING(512) | not null (raw text, truncated to 512) |
| reason | STRING(32) | `malformed` \| `not_custodian` \| `unavailable` \| `source_missing` |

## lh_destinations: Destination

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK | |
| case_id | BIGINT | not null | |
| type | STRING(16) | not null | `webdav` \| `s3` \| `relativity` |
| name | STRING(255) | not null | |
| endpoint | STRING(2000) | not null | absolute `https://` URL. `http://` is allowed only if onprem. |
| onprem | BOOLEAN | not null, default false | allowed only if the endpoint host ∈ approved list (FR-038) |
| credentials | TEXT | not null | `ICrypto::encrypt(json)`. Never returned in full. |
| credential_hint | STRING(64) | nullable | masked username or access key ID |
| created_by / updated_by | STRING(64) | | |
| created_at / updated_at | BIGINT | | |
| last_test_status | INTEGER | nullable | |
| last_test_message | TEXT | nullable | ≤ 4096 bytes |

## lh_deliveries: Delivery

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK | |
| export_id | BIGINT | not null | |
| destination_id | BIGINT | not null | |
| status | STRING(16) | not null | `queued` \| `in_progress` \| `retrying` \| `delivered` \| `failed` |
| attempts | INTEGER | default 0 | |
| first_attempt_at | BIGINT | nullable | retry window anchor (24h) |
| last_attempt_at | BIGINT | nullable | |
| next_attempt_at | BIGINT | nullable | |
| last_http_status | INTEGER | nullable | |
| last_message | TEXT | nullable | ≤ 4096 bytes |
| requested_by | STRING(64) | not null | |

**State transitions**: `queued → in_progress → delivered`, or `in_progress → retrying → in_progress …`, or `→ failed` once `now - first_attempt_at ≥ 24h`. Backoff is 1, 2, 4 … minutes, capped at 60 (R15).

## lh_case_log: Case log entry

| Column | Type | Constraints | Notes |
|---|---|---|---|
| id | BIGINT | PK | |
| case_id | BIGINT | not null | |
| actor | STRING(64) | not null | user ID or `system` |
| action | STRING(64) | not null | from the action catalogue in [contracts/notifications-and-audit.md](./contracts/notifications-and-audit.md) |
| subject_type | STRING(32) | nullable | `member`, `custodian`, `item`, `search`, `export`, `destination`, `delivery`, `tag`, … |
| subject | STRING(512) | nullable | e.g. user ID, item ref, export ID |
| details | TEXT | nullable | JSON |
| created_at | BIGINT | not null | |

Index: `lh_log_case_time_idx (case_id, created_at)`.

**Rules**: Insert-only (FR-042). The mapper has no update or delete, except bulk removal during case deletion, after archiving to the admin audit log (R16).

## App configuration (`IAppConfig`, app `legal_hold`)

| Key | Type | Default | Who may change |
|---|---|---|---|
| `default_hold_type` | string | `notified` | admin, delegated managers |
| `notice_template` | string (text) | localised default text | admin, delegated managers |
| `reminder_interval_unack_days` | int | 14 | admin, delegated managers |
| `reminder_interval_ack_days` | int | 90 | admin, delegated managers |
| `export_retention_days` | int | 30 | admin, delegated managers |
| `approved_onprem_hosts` | array (JSON list of lowercase host names) | `[]` | **instance admins only**, with each change audited |

## Value objects (not persisted)

- **ItemReference** `{source, uid, itemId}`, with `parse()` and `toString()` ([contracts/item-reference.md](./contracts/item-reference.md)).
- **CaseRole** enum: `Owner`, `Member`, `Admin`.
- **HoldType** enum: `Notified`, `Silent`.
- **PreservationReason** enum: `Deletion`, `Overwrite`, `TrashPurge`, `VersionExpiry`, `MovedOut`.
- **SearchFilter**: validated filter tree, convertible to `ISearchOperator`.
