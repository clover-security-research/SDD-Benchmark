# Data Model: Legal Hold and eDiscovery

All tables are prefixed `lh_` (the server adds `oc_`). Timestamps are Unix seconds. UIDs are `string(64)`. Text fields have the length limits noted and are always rendered as plain text.

| Table | Fields (key ones) | Notes |
|---|---|---|
| `lh_cases` | `id` PK, `name`(255), `matter_number`(64), `description`(4000), `owner_uid`, `status` (`open`/`closed`), `default_hold_type` (`notified`/`silent`), `notice_text`(4000), `created_at`, `closed_at`, `deleted_at` null | Soft-deleted row kept so log references stay valid. |
| `lh_members` | `id`, `case_id` FK, `uid`, `added_by`, `added_at` | Unique (`case_id`,`uid`). Not the owner. Guests allowed. |
| `lh_custodians` | `id`, `case_id`, `uid`, `hold_type`, `added_by`, `added_at`, `released_at` null, `notice_sent_at`, `acknowledged_at`, `last_reminder_at`, `mail_error` | Unique active (`case_id`,`uid`). A silent custodian cannot also be a member (validated in the service). |
| `lh_holds` | `uid` PK, `since` (earliest start), `open_count`, `state` (`protecting`/`active`) | Derived aggregate used by the hot-path check. Updated in the same transaction as custodian changes. |
| `lh_holds_epoch` | single row, `value` | Bumped on every hold change (R2). |
| `lh_preserved` | `id`, `uid`, `file_id` null, `path`, `reason` (`deleted`/`overwritten`/`existing_trash`/`existing_version`), `size`, `sha256`, `created_at`, `storage_key` | Rows removed only by `PurgeReleased`. |
| `lh_searches` | `id`, `case_id`, `created_by`, `scope` (JSON uids or `all`), `sources` (JSON), `filter` (JSON), `status` (`queued`/`running`/`done`/`failed`), `started_at`, `finished_at` | |
| `lh_search_custodians` | `search_id`, `uid`, `status`, `incomplete` bool, `reason` | Incomplete flags per custodian (FR-018). |
| `lh_results` | `id`, `search_id`, `item_ref`, `uid`, `provider`, `properties` (JSON snapshot) | |
| `lh_tags` | `id`, `case_id`, `item_ref`, `tag`, `tagged_by`, `tagged_at` | Unique (`case_id`,`item_ref`,`tag`). |
| `lh_tag_defs` | `id`, `case_id`, `name`(64), `builtin` bool | Built-in: Responsive, Privileged, Not responsive. |
| `lh_exports` | `id`, `case_id`, `created_by`, `source` (`resultset`/`refs`), `source_id`, `tag_filter`, `status`, `item_count`, `storage_key`, `sha256`, `expires_at`, `created_at` | |
| `lh_export_items` | `export_id`, `item_ref`, `outcome` (`exported`/`rejected`), `reason` | Per-reference report (FR-025). |
| `lh_destinations` | `id`, `case_id`, `name`, `type` (`webdav`/`s3`/`relativity`), `endpoint`, `credentials` (encrypted JSON), `on_premises` bool | Secrets never returned. |
| `lh_deliveries` | `id`, `export_id`, `destination_id`, `status` (`pending`/`retrying`/`delivered`/`failed`), `attempts`, `next_attempt_at`, `deadline_at` (+24 h), `last_message` (≤4 KB) | |
| `lh_log` | `id`, `case_id`, `actor_uid`, `action`, `subject` (JSON), `created_at` | Append-only. No update or delete in the mapper. Survives case deletion. |

## Relationships and rules

- Case 1—n members, custodians, searches, tags, exports, destinations. Export 1—n deliveries.
- `lh_holds.open_count` equals the count of active custodian rows on open cases for the uid. When it reaches 0 the row is deleted, expiry resumes, and `PurgeReleased` removes the copies.
- Case closing sets `released_at` on all its custodians in one transaction and decrements holds.
- Deleting a case removes searches, results, tags, exports (and ZIPs), destinations and deliveries, and keeps `lh_cases` (soft), `lh_log` and the admin audit entries.

## State transitions

- Case: `open → closed → deleted` (closed is read-only).
- Custodian: `active → released` (release on removal or closing). Hold type `silent ⇄ notified`. Notified sends a notice, silent stops reminders.
- Hold: `protecting → active` (after the copy of existing trash and versions finishes). Deletes and overwrites are preserved from the first moment, whatever the state.
- Delivery: `pending → retrying → delivered | failed` (24 h window).
