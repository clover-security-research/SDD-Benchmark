# Data Model: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

All tables are created by an `OCP\Migration\SimpleMigrationStep` in `apps/legal_hold/lib/Migration/`. Entities extend `OCP\AppFramework\Db\Entity`, mappers extend `QBMapper`. Timestamps are Unix seconds (`BIGINT`). User IDs are `STRING(64)` like core. Table names are prefixed `legal_hold_` and stay within core's identifier length limits.

## Entity overview

```text
legal_hold_cases 1─┬─* legal_hold_members
                   ├─* legal_hold_custodians *─1 (account) 1─0..1 legal_hold_held 1─* legal_hold_preserved
                   ├─* legal_hold_case_tags
                   ├─* legal_hold_review_tags
                   ├─* legal_hold_searches 1─┬─* legal_hold_search_custodians
                   │                         └─* legal_hold_results
                   ├─* legal_hold_exports 1─┬─* legal_hold_export_rejects
                   │                        └─* legal_hold_deliveries *─1 legal_hold_destinations
                   ├─* legal_hold_destinations
                   └─* legal_hold_case_log
```

---

## Case — `legal_hold_cases`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK autoincrement | |
| `name` | STRING(255) | required, trimmed, 1–255 chars |
| `matter_number` | STRING(64) | required, 1–64 chars; not unique (different matters may reuse numbering schemes) |
| `description` | TEXT nullable | ≤ 10 000 chars |
| `owner_uid` | STRING(64) | must be an eDiscovery manager or instance admin on creation and on handover (FR-002, FR-006) |
| `status` | STRING(16) | `open` \| `closed` |
| `default_hold_type` | STRING(16) | `notified` \| `silent`; defaults to the admin setting `default_hold_type` |
| `created_at` | BIGINT | |
| `closed_at` | BIGINT nullable | set when closed |

Indexes: `owner_uid`, `status`.

**State transitions**: `open → closed` (owner/admin; releases all of the case's holds, R10). `open|closed → (deleted)` (owner/admin; hard delete of the case and dependents, releases holds, admin-audit entry). A closed case cannot be reopened in 36.

## Case member — `legal_hold_members`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `case_id` | BIGINT FK→cases | |
| `user_id` | STRING(64) | any existing account, including guests (FR-003); the owner is not stored as a member |
| `added_by` | STRING(64) | |
| `added_at` | BIGINT | |

Unique `(case_id, user_id)`; index `user_id` (case list query). On handover, the previous owner is inserted as a member if the handing-over owner chooses so (US2-3).

## Custodian — `legal_hold_custodians`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | also the notice identifier used by the acknowledge endpoint |
| `case_id` | BIGINT FK→cases | |
| `user_id` | STRING(64) | any existing account including disabled ones (FR-008) |
| `hold_type` | STRING(16) | `notified` \| `silent` (FR-009) |
| `added_by` | STRING(64) | |
| `added_at` | BIGINT | |
| `notice_sent_at` | BIGINT nullable | last notice or reminder |
| `notice_email_status` | STRING(16) nullable | `sent` \| `failed` \| `no_address` \| `pending` |
| `acknowledged_at` | BIGINT nullable | |
| `next_reminder_at` | BIGINT nullable | null for silent; `notice_sent_at + 14d` before acknowledgement, `+ 90d` after (intervals configurable) |

Unique `(case_id, user_id)` (concurrent adds give one row, R9). Indexes `user_id`, `next_reminder_at`.

**Transitions**:
- Add: silent gets no notice. Notified sends the notice immediately and sets `next_reminder_at`.
- `silent → notified`: sends the notice now.
- `notified → silent`: sets `next_reminder_at = null`. A sent notice is not withdrawn, and the UI warns before confirming.
- Acknowledge: only the custodian, only while notified and the case is open. It sets `acknowledged_at` and reschedules the reminder at 90 d.
- Remove: deletes the row and releases this case's hold (R10). Existing results stay; items become inaccessible in this case.

## Held account — `legal_hold_held` (materialised derived state)

| Field | Type | Rules |
|---|---|---|
| `user_id` | STRING(64) PK | |
| `held_since` | BIGINT | earliest start of the current uninterrupted hold |
| `released_at` | BIGINT nullable | null while held; set when the last open-case custodian entry ends |

**Invariant** (enforced in every transaction that touches custodians or case status, under lock `legal_hold/held/<uid>`): `released_at IS NULL` ⇔ ∃ custodian row for `user_id` in a case with `status = open`. The row is deleted only by the nightly cleanup after re-checking the invariant (R10). `HoldStateService::isHeld(uid)` is a PK lookup with `released_at IS NULL`.

## Preserved copy — `legal_hold_preserved`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `user_id` | STRING(64) | custodian whose home storage the content came from |
| `file_id` | BIGINT | filecache ID of the original file (the `files` item ID); for trash/version items, the ID of the trash/version node and, where resolvable, `origin_file_id` |
| `origin_file_id` | BIGINT nullable | the original `files/` file ID for trashed or versioned content (from `files_trash` / version metadata) |
| `path` | STRING(4000) | internal path at capture time (`files/…`, `files_trashbin/…`, `files_versions/…`) |
| `name` | STRING(255) | original file name |
| `reason` | STRING(24) | `deleted` \| `overwritten` \| `trash_purged` \| `version_expired` \| `moved_out` |
| `sha256` | STRING(64) | blob key; blob at `/<uid>/files_legalhold/blobs/<sha256[0..1]>/<sha256>` |
| `size` | BIGINT | |
| `mtime` | BIGINT | modification time of the captured content |
| `captured_at` | BIGINT | |

Indexes: `(user_id, file_id)`, `(user_id, origin_file_id)`, `(user_id, sha256)`.

**Rules**: Never visible through Files, DAV, trashbin or versions (FR-017). Lookups always include `user_id = <named custodian>` (FR-026). Rows and blobs are deleted only by the nightly cleanup for released accounts.

## Case tag — `legal_hold_case_tags`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `case_id` | BIGINT FK | |
| `name` | STRING(64) | unique per case; built-ins `responsive`, `privileged`, `not_responsive` are implicit and not stored |
| `created_by`, `created_at` | | |

## Review tag — `legal_hold_review_tags`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `case_id` | BIGINT FK | |
| `item_ref` | STRING(1024) | canonical item reference (see below) |
| `tag` | STRING(64) | built-in key or a case tag name |
| `tagged_by`, `tagged_at` | | |

Unique `(case_id, item_ref, tag)`. These rows are independent of result sets, so they survive result set deletion (US3-3). They are never exposed outside the case (FR-028).

## Search / result set — `legal_hold_searches`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `case_id` | BIGINT FK | |
| `name` | STRING(255) | |
| `scope` | JSON (TEXT) | `{"all": true}` or `{"custodians": ["uid", …]}`; each must be a current custodian at submission and is re-checked per run (FR-020) |
| `sources` | JSON | list of provider IDs, each registered |
| `filter` | JSON nullable | serialised operator tree (see [contracts/ocs-api.md](./contracts/ocs-api.md#filter-grammar)); only `searchable` properties of the chosen sources |
| `status` | STRING(16) | `queued` → `running` → `completed` \| `failed` |
| `created_by`, `created_at`, `completed_at` | | |

## Search custodian status — `legal_hold_search_custodians`

| Field | Type | Rules |
|---|---|---|
| `search_id` | BIGINT FK | |
| `user_id` | STRING(64) | |
| `status` | STRING(16) | `pending` \| `complete` \| `incomplete` \| `skipped` (no longer a custodian) |
| `reason` | TEXT nullable | per source, e.g. `files: account unavailable` |
| `item_count` | INT | |

PK `(search_id, user_id)`.

## Result — `legal_hold_results`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `search_id` | BIGINT FK | |
| `item_ref` | STRING(1024) | |
| `user_id` | STRING(64) | custodian |
| `source` | STRING(32) | |
| `item_id` | STRING(512) | |
| `title` | STRING(255) | |
| `properties` | JSON | selectable, non-detail-only metadata at search time, plus `metadataErrors` |

Index `(search_id, user_id)`.

## Item reference (value object, not stored separately)

`<source>:<uid>:<itemId>`. Parsed with at most 3 parts. `source` matches `^[a-z0-9_]+$` and is a registered provider; `uid` matches `^[a-zA-Z0-9 _.@\-']+$`; `itemId` is non-empty. Otherwise it is malformed and rejected. See [contracts/item-reference.md](./contracts/item-reference.md).

## Export — `legal_hold_exports`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `case_id` | BIGINT FK | |
| `origin` | STRING(16) | `result_set` \| `references` |
| `search_id` | BIGINT nullable | when `origin = result_set` |
| `tag_filter` | STRING(64) nullable | |
| `references` | stored in a temporary appdata file `exports/<caseId>/<exportId>.refs`, not the DB | ≤ 50 000 lines (US5-3) |
| `status` | STRING(16) | `queued` → `building` → `ready` \| `failed`; `ready` → `expired` after retention |
| `item_count`, `rejected_count` | INT | |
| `archive_size` | BIGINT nullable | |
| `archive_sha256` | STRING(64) nullable | |
| `created_by`, `created_at`, `expires_at` | | `expires_at = created_at + export_retention_days` |

## Export reject — `legal_hold_export_rejects`

| Field | Type | Rules |
|---|---|---|
| `export_id` | BIGINT FK | |
| `line` | INT | 1-based input line |
| `input` | STRING(1024) | the raw value, truncated |
| `reason` | STRING(24) | `malformed` \| `unknown_source` \| `not_custodian` \| `not_found` |

## Destination — `legal_hold_destinations`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `case_id` | BIGINT FK | |
| `type` | STRING(16) | `webdav` \| `s3` \| `relativity` |
| `name` | STRING(255) | |
| `endpoint` | STRING(2048) | absolute URL; `https` (or `http` only for allow-listed hosts with HTTP permitted) |
| `options` | JSON | non-secret per-type options (S3 bucket, region, prefix; Relativity workspace ID; WebDAV target folder) |
| `username` / `access_key` | STRING(255) nullable | non-secret identifier, may be returned |
| `secret` | TEXT | `ICrypto::encrypt()` output; **never returned** (FR-032) |
| `on_premises` | BOOL | only effective if the host is on the admin allow-list |
| `created_by`, `created_at`, `updated_at` | | |

## Delivery — `legal_hold_deliveries`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | |
| `export_id` | BIGINT FK | |
| `destination_id` | BIGINT FK | |
| `status` | STRING(16) | `queued` → `uploading` → `delivered` \| `retrying` → … \| `failed` (24 h after `first_attempt_at`) |
| `attempts` | INT | |
| `first_attempt_at`, `last_attempt_at` | BIGINT nullable | |
| `last_status_code` | INT nullable | |
| `last_response` | TEXT nullable | ≤ 4096 bytes, control characters stripped |

## Case log entry — `legal_hold_case_log`

| Field | Type | Rules |
|---|---|---|
| `id` | BIGINT PK | monotonically increasing; defines order |
| `case_id` | BIGINT | indexed |
| `actor` | STRING(64) | user ID, or `system` for jobs |
| `action` | STRING(48) | one of the identifiers below |
| `subject` | JSON | e.g. `{"user":"jdoe"}`, `{"itemRef":"files:jdoe:48211"}`, `{"exportId":7}` |
| `created_at` | BIGINT | |

Append-only: no update/delete API. Rows are removed only with the whole case.

### Case log actions

`case.opened`, `case.updated`, `case.closed`, `case.deleted` (admin audit only, since the log is deleted with the case), `case.handed_over`, `member.added`, `member.removed`, `custodian.added`, `custodian.removed`, `custodian.hold_type_changed`, `notice.sent`, `notice.reminder_sent`, `notice.email_failed`, `notice.acknowledged`, `search.created`, `search.rerun`, `search.deleted`, `search.completed`, `item.opened`, `item.downloaded`, `item.access_refused`, `tag.created`, `tag.applied`, `tag.removed`, `export.created`, `export.completed`, `export.downloaded`, `export.expired`, `destination.added`, `destination.changed`, `destination.removed`, `destination.tested`, `delivery.started`, `delivery.completed`, `delivery.failed`.

## Admin configuration (`IAppConfig`, app `legal_hold`, declared in a config lexicon)

| Key | Type | Default |
|---|---|---|
| `default_hold_type` | string | `notified` |
| `notice_template` | string (Markdown-free plain text with `{case}`, `{matter}` placeholders) | built-in translated text |
| `reminder_unacknowledged_days` | int | 14 |
| `reminder_acknowledged_days` | int | 90 |
| `export_retention_days` | int | 30 |
| `onprem_allowlist` | array (JSON) | `[]`; entries `{"host": "review.corp.example", "allowHttp": false}` (exact host match, lowercase, IDNA-normalised) |
