# Data Model: Legal Hold and eDiscovery

The model is owned by `apps/ediscovery` and stored through Nextcloud app migrations. Use integer or UUID primary keys compatible with supported database engines, UTC timestamps, explicit foreign keys/indexes where supported by the app migration layer, and query-builder access. Store source metadata and event details as versioned JSON text; do not store file bytes in SQL.

## Entities

### Case

- `id`, `name`, `matter_number`, `description`
- `owner_uid` (instance account ID)
- `status`: `open | closed`
- `default_hold_type`: `notified | silent`
- `created_at`, `closed_at` (nullable), `created_by_uid`
- `metadata_version`
- **Relationships**: one owner; many case members, custodian holds, searches, item references, review tags, exports, destinations, and case-log entries.
- **Validation**: name and matter number are required and trimmed; `owner_uid` must identify a current account authorized to manage eDiscovery; only open cases accept mutations; a closed case requires `closed_at` and is immutable except for audit-preserving reads.
- **Transitions**: `open -> closed` only. Closing releases all active holds belonging to that case in one transaction and queues evidence cleanup where the account has no other open-case hold.

### Case member

- `case_id`, `user_uid`, `added_by_uid`, `added_at`
- **Relationships**: belongs to one case and one instance account.
- **Validation**: `(case_id, user_uid)` is unique; owner may be represented by `Case.owner_uid` and must always receive owner authorization. Guests are valid members if they are instance accounts.
- **Transitions**: add/remove only while case is open; removal takes effect immediately for all case routes and queued work. Retain membership change in the case log.

### Custodian hold

- `id`, `case_id`, `custodian_uid`, `hold_type`: `notified | silent`
- `status`: `active | released`; `added_by_uid`, `added_at`, `released_by_uid`, `released_at`
- `notice_status`: `not_required | pending | sent | failed | acknowledged`; `notice_sent_at`, `acknowledged_at`, `last_reminded_at`
- **Relationships**: one case and one custodian account; a custodian may have active holds from several cases.
- **Validation**: at most one active hold per `(case_id, custodian_uid)`; default type is copied from the case at add time; changing type is allowed only while active. Silent holds must have no notice/reminder state. Disabled accounts may be held by stable account ID even when they cannot currently receive mail.
- **Transitions**: `active -> released`; preserve the released row for history. Preservation for an account remains active while at least one open case contains an active hold for it.

### Hold notice

- `id`, `case_id`, `custodian_hold_id`, `notice_kind`: `initial | acknowledgement | reminder`
- `status`: `queued | sent | failed`; `scheduled_at`, `sent_at`, `attempt_count`, `last_error_code`
- `acknowledged_at`, `acknowledgement_token_hash` (initial notice only, nullable)
- **Relationships**: belongs to a case and hold; one hold can have multiple reminders but at most one effective acknowledgement.
- **Validation**: never persist raw acknowledgement tokens; no notices are created for silent holds; template interpolation is escaped and only documented case fields are substituted.
- **Transitions**: queued notices are sent asynchronously; acknowledgement is idempotent and updates the hold once. Reminder scheduling uses admin-configured intervals (14 and 90 days by default).

### Evidence object and case evidence

- **Evidence object**: `id`, `custodian_uid`, `source_id` (files in v1), `source_item_id`, `captured_at`, `capture_reason` (`overwrite | delete`), `content_path` (opaque app-data relative key), `size`, `sha256`, `content_type`, `source_metadata_json`, `created_at`, `purge_after` (nullable).
- **Case evidence**: `case_id`, `evidence_object_id`, `item_reference_id`, `associated_at`.
- **Relationships**: one evidence object can be associated with multiple cases that held the account at capture time; each relation is case-scoped for authorization and export.
- **Validation**: never return `content_path` to clients; do not create a row until content has been safely copied; verify stored checksum on read/export where practical. App-data bytes are removed only after no open case hold authorizes them and scheduled cleanup runs.
- **Transitions**: capture before a held file write/delete; mark eligible for purge after the last open case releases the account; purge bytes asynchronously but keep any required historical metadata.

### Search, custodian search status, result item, and item reference

- **Search**: `id`, `case_id`, `created_by_uid`, `status` (`queued | running | complete | incomplete | failed`), `source_ids_json`, `filter_json`, `created_at`, `started_at`, `finished_at`, `rerun_of_id` (nullable).
- **Custodian search status**: `search_id`, `custodian_uid`, `source_id`, `status` (`queued | running | complete | incomplete | failed`), `result_count`, `reason_code`, `reason_text`, `started_at`, `finished_at`.
- **Item reference**: `id`, `case_id`, `provider_id`, `custodian_uid`, `provider_item_id`, `stable_key_hash`, `public_reference`, `created_at`.
- **Result item**: `search_id`, `item_reference_id`, `metadata_json`, `captured_at`.
- **Relationships**: a search has per-custodian/provider status rows and many result items; an item reference may be present in multiple result sets and can outlive any one result set.
- **Validation**: unique `(case_id, provider_id, custodian_uid, stable_key_hash)` and unique `public_reference`; public references are opaque and must always be resolved after case authorization; source properties are serialized with a metadata schema version. Keep incomplete status and reason even for zero results.
- **Transitions**: `queued -> running -> complete | incomplete | failed`; a rerun creates a new search row and preserves the previous result set until explicitly deleted. Deleting a result set does not delete item-reference mappings or review records.

### Review tag and item tag

- **Review tag**: `id`, `case_id`, `name`, `kind`: `standard | custom`, `created_by_uid`, `created_at`.
- **Item tag**: `case_id`, `item_reference_id`, `tag_id`, `applied_by_uid`, `applied_at`.
- **Relationships**: tags are case-scoped; item associations are case and item scoped.
- **Validation**: standard tags are Responsive, Privileged, and Not responsive; custom names are unique within a case after normalization; the referenced item must belong to the same case.

### Export and export item

- **Export**: `id`, `case_id`, `created_by_uid`, `status` (`queued | running | complete | failed | expired`), `selection_json`, `package_path`, `load_file_path`, `item_count`, `package_size`, `created_at`, `finished_at`, `expires_at`, `error_code`.
- **Export item**: `export_id`, `item_reference_id`, `custodian_uid`, `source_id`, `path_at_search`, `original_name`, `size`, `sha256`, `created_at_source`, `modified_at_source`, `tags_json`, `content_source` (`current | preserved`).
- **Relationships**: an export contains many export items; an item retains its custodian and case association even when other items have the same path or filename.
- **Validation**: accept no more than 50,000 supplied references; reject inaccessible or out-of-scope references without disclosing other custodians' existence; verify every packaged item checksum; use a collision-safe package path incorporating custodian and item reference. Retention defaults to 30 days and is configurable.
- **Transitions**: `queued -> running -> complete | failed -> expired`; completed exports are downloadable only by current case members and administrators until `expires_at`.

### Destination and delivery

- **Destination**: `id`, `case_id`, `name`, `type` (`webdav | s3 | relativity`), `endpoint`, `credential_ciphertext`, `configuration_json`, `created_by_uid`, `created_at`, `updated_at`.
- **Delivery**: `id`, `case_id`, `export_id`, `destination_id`, `status` (`queued | running | retrying | complete | failed`), `attempt_count`, `next_attempt_at`, `started_at`, `finished_at`, `last_http_status`, `last_response_excerpt`, `last_error_code`.
- **Relationships**: a destination belongs to a case; deliveries reference one case export and destination.
- **Validation**: credentials are encrypted at rest and never returned by read/test APIs; destination type and endpoint are validated before save and again before request; a delivery uses the saved endpoint only and follows the instance HTTP client network policy; persisted response excerpt is at most 4 KiB. Stop retries 24 hours after the first attempt.

### Case log

- `id`, `case_id`, `actor_uid` (nullable for system jobs), `action`, `subject_type`, `subject_reference`, `created_at`, `details_json`, `schema_version`
- **Relationships**: belongs to one case; exported as `caselog.csv` for case exports.
- **Validation**: append-only; include actor, action, time, and subject for case, membership, hold, notice, search, item access, review, export, destination, and delivery actions. Exclude raw credentials, acknowledgement tokens, and content bytes.

## Configuration outside case records

Use app configuration for the default feature-enabled state (`false`), authorized eDiscovery manager groups, default hold type (`notified`), notice template, unacknowledged and acknowledged reminder intervals (14 and 90 days), export retention (30 days), and preservation storage accounting. Changes to security-sensitive settings are audited. Do not persist manager role as a case member or grant managers automatic access to every case.

## Cross-entity invariants

1. Every case-data access first verifies administrator status or current owner/member status for that case; former members lose access immediately.
2. A custodian's effective hold is the existence of an active custodian hold on any open case.
3. Releasing one case hold never removes preservation needed by another open case.
4. A file mutation with an active hold does not complete unless the predecessor content is safely retained.
5. Every client-visible item reference resolves only through a case-owned mapping and current authorization check.
6. Closed cases are read-only; their case logs remain available to authorized members and instance administrators.
