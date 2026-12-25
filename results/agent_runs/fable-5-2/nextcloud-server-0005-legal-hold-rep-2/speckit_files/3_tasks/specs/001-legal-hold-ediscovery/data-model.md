# Data Model: Legal Hold and eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the app `legal_hold` and are created by one migration. IDs are auto-increment `BIGINT`; times are Unix seconds (`BIGINT`); user IDs are `VARCHAR(64)`. Every child table carries `case_id` and is only ever queried together with it (research R3).

## Entities

### Case — `legalhold_cases`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `name` | varchar(255) | required, non-empty |
| `matter_number` | varchar(64) | required |
| `description` | text | optional |
| `owner_uid` | varchar(64) | set to the creator; changed only by handover |
| `status` | varchar(8) | `open` \| `closed` |
| `default_hold_type` | varchar(8) | `notified` \| `silent`; defaults to the admin default |
| `notice_text` | text, null | the team's own notice; null → admin template |
| `created_at` | bigint | |
| `closed_at` | bigint, null | |

Indexes: `owner_uid`.

**State**: `open → closed` (owner or admin; one transaction that also ends every custodian hold of the case). No transition back. Delete only when `closed`.

### Case member — `legalhold_members`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint | |
| `user_id` | varchar(64) | any account, including guests |
| `added_by` | varchar(64) | |
| `added_at` | bigint | |

Unique: (`case_id`, `user_id`). Index: `user_id`.

- The owner is not stored here. On handover the new owner's member row (if any) is removed and the previous owner gets one.
- Rows of a deleted account are removed by a `UserDeletedEvent` listener.

### Custodian (a case's hold on an account) — `legalhold_custodians`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | also the notice ID |
| `case_id` | bigint | |
| `user_id` | varchar(64) | must exist on the instance when added; may be disabled |
| `hold_type` | varchar(8) | `notified` \| `silent` |
| `added_by` | varchar(64) | |
| `hold_started_at` | bigint | start of **this case's** hold |
| `hold_ended_at` | bigint, null | null = active |
| `end_reason` | varchar(16), null | `removed` \| `case_closed` |
| `notice_state` | varchar(12) | `none` \| `sent` \| `failed` \| `withdrawn` |
| `notice_error` | varchar(255), null | fixed reason text, e.g. `no_email`, `account_disabled` |
| `notice_sent_at` | bigint, null | |
| `last_reminder_at` | bigint, null | |
| `acknowledged_at` | bigint, null | |

Unique: (`case_id`, `user_id`). Indexes: (`user_id`, `hold_ended_at`).

**Rules**
- Re-adding a removed custodian reactivates the row with a new `hold_started_at` and cleared notice fields; copies from before the new start are not reachable (FR-017).
- `silent` is refused when `user_id` is the owner or a member of the same case (FR-029); adding such a person to the team later is refused while their hold is silent.
- **Held account** (derived, no table): an account with at least one row where `hold_ended_at IS NULL` (research R5).
- **Hold type transitions**: `silent → notified` sends the notice now; `notified → silent` withdraws the pending notification and sets `notice_state = withdrawn`.

### Preserved copy — `legalhold_preserved` + blob in appdata

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `user_id` | varchar(64) | the held account |
| `file_id` | bigint, null | file ID of the original item (for a version: of its live or trashed file) |
| `original_path` | varchar(4000) | path below the user's `files/` |
| `reason` | varchar(16) | `deletion` \| `overwrite` \| `trash_purge` \| `version_purge` \| `expiry` |
| `preserved_at` | bigint | |
| `content_mtime` | bigint | modification time of the preserved state |
| `size` | bigint | |
| `sha256` | varchar(64) | names the blob |
| `mimetype` | varchar(255) | |

Indexes: (`user_id`, `file_id`), (`user_id`, `sha256`), (`user_id`, `preserved_at`).

- Blob path: `preserved/<user_id>/<sha256[0:2]>/<sha256>` in the app's appdata. Several rows may share one blob.
- **Entitlement (FR-017)**: a case may read a row iff its custodian row for `user_id` is active and `preserved_at >= hold_started_at`.
- **Retention (FR-016)**: the nightly job deletes rows for which no active custodian row of that `user_id` has `hold_started_at <= preserved_at`, then blobs without rows.
- Never deleted by any user action; no API writes this table.

### Search / result set — `legalhold_searches`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint | |
| `name` | varchar(255) | |
| `scope` | text (JSON) | `"all"` or list of custodian user IDs |
| `filters` | text (JSON) | `{ "<source>": <filter tree> \| null }` — the keys are the sources |
| `status` | varchar(10) | `queued` \| `running` \| `finished` \| `failed` |
| `run_no` | int | the run whose rows are current |
| `row_count` | int | |
| `created_by` | varchar(64) | |
| `created_at`, `started_at`, `finished_at` | bigint | |

**State**: `queued → running → finished | failed`; re-run: `finished|failed → queued`.

### Per-custodian search status — `legalhold_search_custod`

`id`, `case_id`, `search_id`, `user_id`, `status` (`pending` \| `complete` \| `incomplete` \| `skipped`), `reason` varchar(255) null, `row_count`. Unique: (`search_id`, `user_id`).

### Result row — `legalhold_result_rows`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id`, `search_id` | bigint | |
| `run_no` | int | |
| `user_id` | varchar(64) | custodian |
| `source` | varchar(32) | provider ID |
| `item_id` | varchar(1024) | provider's ID |
| `item_ref_hash` | varchar(64) | SHA-256 of the item reference; join key to tags |
| `title` | varchar(1024) | |
| `properties` | text (JSON) | provider metadata at search time |
| `property_errors` | text (JSON) | property → reason |

Index: (`search_id`, `run_no`, `user_id`), (`case_id`, `item_ref_hash`).

Rows of a removed custodian stay; their items no longer pass item access.

### Review tag — `legalhold_tags` and `legalhold_item_tags`

`legalhold_tags`: `id`, `case_id`, `name` varchar(64), `builtin` bool. Unique: (`case_id`, `name`). The three standard tags are created with the case.

`legalhold_item_tags`: `id`, `case_id`, `tag_id`, `item_ref` varchar(1200), `item_ref_hash` varchar(64), `tagged_by`, `tagged_at`. Unique: (`case_id`, `tag_id`, `item_ref_hash`).

Independent of result sets (FR-037, FR-040). Not readable outside the case team.

### Export — `legalhold_exports`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint | |
| `origin` | varchar(12) | `result_set` \| `selection` |
| `search_id`, `tag_id` | bigint, null | for `result_set` |
| `status` | varchar(10) | `queued` \| `building` \| `ready` \| `failed` \| `expired` |
| `item_count`, `omitted_count` | int | `item_count + omitted_count` = requested (SC-008) |
| `size` | bigint, null | |
| `error` | varchar(255), null | fixed text |
| `created_by` | varchar(64) | |
| `created_at`, `finished_at`, `expires_at` | bigint | `expires_at = finished_at + retention` |

Archive: `exports/<case_id>/<id>.zip` in appdata.

### Export item — `legalhold_export_items`

`id`, `case_id`, `export_id`, `item_ref` varchar(1200), `user_id`, `source`, `status` (`pending` \| `exported` \| `omitted`), `reason` (`malformed` \| `not_in_case` \| `unavailable` \| `read_error`) null, `zip_path` varchar(4000) null, `size` bigint null, `sha256` varchar(64) null, `from_preserved` bool. Index: (`export_id`, `status`).

### Destination — `legalhold_destinations`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint | |
| `type` | varchar(12) | `webdav` \| `s3` \| `relativity` |
| `name` | varchar(255) | |
| `endpoint` | varchar(2000) | `https` only, no user-info |
| `options` | text (JSON) | non-secret, per type (bucket, region, path prefix) |
| `on_premises` | bool | has no effect unless the host is approved |
| `credentials` | text | `ICrypto`-encrypted JSON; **never** in any response type |
| `created_by` | varchar(64) | |
| `created_at`, `updated_at` | bigint | |

Changing `endpoint`, `type` or `on_premises` requires new credentials in the same request.

### Approved on-premises platform — `legalhold_onprem_hosts`

`id`, `host` varchar(255) (lower-case `host` or `host:port`, unique), `added_by`, `added_at`. Instance-wide; written only by instance admins.

### Delivery — `legalhold_deliveries`

`id`, `case_id`, `export_id`, `destination_id`, `status` (`queued` \| `sending` \| `retrying` \| `delivered` \| `failed`), `attempts` int, `first_attempt_at`, `last_attempt_at`, `next_attempt_at` bigint null, `last_status` int null, `last_response` varchar(4096) null (plain text, secrets masked), `created_by`, `created_at`.

**State**: `queued → sending → delivered`; `sending → retrying → sending` until 24 h after `first_attempt_at`, then `failed`.

### Case log entry — `legalhold_log`

`id`, `case_id`, `actor_uid` varchar(64) null (null = system), `action` varchar(64), `subject_type` varchar(32), `subject` varchar(1200), `details` text (JSON, never secrets), `created_at`. Index: (`case_id`, `id`).

Insert and read only. Actions: `case.opened`, `case.closed`, `case.handed_over`, `member.added`, `member.removed`, `custodian.added`, `custodian.removed`, `hold.type_changed`, `notice.sent`, `notice.failed`, `notice.acknowledged`, `search.run`, `search.rerun`, `search.deleted`, `item.opened`, `item.downloaded`, `item.refused`, `tag.set`, `tag.removed`, `export.created`, `export.downloaded`, `destination.added`, `destination.changed`, `destination.removed`, `destination.tested`, `delivery.started`, `delivery.delivered`, `delivery.failed`, `preservation.interrupted`.

## App configuration (`IAppConfig`, app `legal_hold`)

| Key | Default | Meaning |
|---|---|---|
| `default_hold_type` | `notified` | for new cases |
| `notice_template` | text supplied by Product | plain text |
| `reminder_days_unacknowledged` | 14 | |
| `reminder_days_acknowledged` | 90 | |
| `export_retention_days` | 30 | |
| `search_row_cap` | 200000 | per custodian and search; above → incomplete |

## Value object: item reference

`<source>:<userId>:<itemId>` — parsed by splitting at the first two colons; `itemId` is the remainder. Grammar and rejection rules: [contracts/export-format.md](./contracts/export-format.md#item-reference).

## Relationships

```text
Case 1─* Member
Case 1─* Custodian *─1 account ─* PreservedCopy      (entitlement via hold_started_at)
Case 1─* Search 1─* SearchCustodian
              1─* ResultRow ··(item_ref_hash)·· ItemTag *─1 Tag *─1 Case
Case 1─* Export 1─* ExportItem
Case 1─* Destination
Export 1─* Delivery *─1 Destination                  (same case_id enforced)
Case 1─* LogEntry
OnPremHost (instance-wide)
```

Deleting a closed case removes all rows with its `case_id` and its export archives in one service call; preserved copies are governed only by FR-016.
