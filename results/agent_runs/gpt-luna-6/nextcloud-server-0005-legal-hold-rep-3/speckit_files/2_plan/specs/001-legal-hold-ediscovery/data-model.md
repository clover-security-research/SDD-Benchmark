# Data Model: Legal Hold and eDiscovery

The app owns workflow metadata in app migrations and stores preserved file bytes and generated packages in app-private storage. IDs below are app-generated opaque identifiers unless otherwise stated. User identities use Nextcloud account IDs, not display names or email addresses, as stable keys.

## Entities

### Case

- `id`: opaque primary key.
- `name`, `matter_number`, `description`: required name and matter number; optional description.
- `owner_id`: Nextcloud account ID of the owner.
- `status`: `open` or `closed`; closed cases are read-only.
- `default_hold_type`: `notified` or `silent`.
- `created_at`, `updated_at`, `closed_at`: UTC timestamps; `closed_at` is set on closure.
- Relationships: one owner; many members, custodian holds, searches, review tags, exports, destinations, deliveries, and case log entries.
- Validation: only owners or instance administrators may transfer ownership, close, or delete. Deletion is refused once custodians, searches, exports, or deliveries exist. Cases with activity remain auditable.

### Case member

- `case_id`, `account_id`: composite unique key.
- `added_by`, `added_at`: actor account ID and UTC timestamp.
- Relationship: grants case access to one account; membership is independent per case.
- Validation: owner controls membership; members and owners can perform case work; members cannot perform owner-only actions. An administrator can oversee cases.

### Custodian hold

- `id`, `case_id`, `custodian_id`: relationship between a case and a Nextcloud account.
- `hold_type`: `notified` or `silent`, initialized from the case default and mutable while active.
- `state`: `active` or `released`.
- `added_by`, `added_at`, `released_by`, `released_at`: actor and UTC timestamps.
- `acknowledged_at`, `last_notice_at`, `next_notice_at`: per-case notice state; unset for silent holds until notified.
- Relationships: references one case and one custodian; a custodian can have active holds in multiple cases.
- Validation: user operations and storage retention stay protected while any active hold exists for the custodian. Releasing one hold does not release another. Disabled accounts remain eligible custodians.

### Preserved item

- `id`, `custodian_id`, `file_id`: stable source account and file identity, with original file identity retained across rename/move where the platform supports it.
- `storage_key`: opaque locator into app-private preserved-byte storage.
- `original_path`, `original_name`, `mime_type`, `size`, `checksum_sha256`: capture-time properties and integrity metadata.
- `captured_at`, `released_at`, `purge_after`: UTC timestamps; `purge_after` is set only when the last active hold releases.
- Relationships: one custodian can have many preserved snapshots; each snapshot is protected by the active holds for that custodian.
- Validation: copies cannot be read by a custodian or unrelated user through ordinary file APIs. Case members must pass case authorization before retrieval. Scheduled cleanup may purge only after no active holds remain.

### Search and result set

- **Search**: `id`, `case_id`, `created_by`, selected custodian IDs, source set, normalized filter, state (`queued`, `running`, `completed`, `completed_with_errors`, `failed`), timestamps, and failure summary.
- **Result set**: `id`, `search_id`, completion state, timestamps, and aggregate counts.
- **Search custodian status**: result-set ID, custodian ID, source, completeness (`complete`, `incomplete`, `unavailable`, `truncated`, `failed`), and bounded reason.
- **Search result item**: result-set ID, stable item reference, custodian ID, source, source-native ID, capture-time properties, and source-specific metadata needed for review.
- Relationships: search belongs to a case; result set belongs to a search; result items and per-custodian statuses belong to a result set.
- Validation: each reference is scoped to source, custodian account ID, and source-native item ID. Snapshot metadata describes the item at search time; the viewer resolves current state separately. A deleted held file can resolve through the preserved-item service.

### Item reference and review tag

- **Item reference**: stable serialized tuple of source, custodian account ID, and source-native item ID. It is opaque to clients and must not grant access by possession alone.
- **Review tag**: `id`, `case_id`, item reference, tag name, `created_by`, `created_at`.
- Validation: a tag applies only to the referenced item in that case. Standard tags and case-defined tags share the case-scoped association. Duplicate identical tag assignments are idempotent.

### Export

- `id`, `case_id`, `created_by`, source result-set ID or submitted item-reference selection, optional tag filter.
- `state`: `queued`, `running`, `completed`, `completed_with_errors`, `failed`, or `expired`.
- `created_at`, `completed_at`, `expires_at`, package storage key, item counts, and bounded failure summary.
- Relationships: has item outcomes, one native file entry per successfully materialized item, one CSV load file, and a case-log CSV snapshot.
- Validation: at most 50,000 submitted references. Reject inaccessible items without revealing their details. The load file includes the specified source and custodian fields, item metadata, SHA-256, dates, and case review tags. Package deletion after expiry does not delete the case log.

### Destination and delivery

- **Destination**: `id`, `case_id`, protocol (`webdav`, `s3_compatible`, `relativity`), endpoint/configuration fields, credential reference, `created_by`, timestamps, and enabled state.
- **Delivery**: `id`, `export_id`, `destination_id`, state (`queued`, `running`, `succeeded`, `retrying`, `failed`), attempt count, first/last attempt timestamps, next retry time, response status, and a response summary capped at 4 KB.
- Validation: credentials are stored through server secret/configuration facilities rather than copied into logs or responses. Retry schedule uses backoff and stops within 24 hours. Destination validation must permit policy-approved private networks while checking the target on each request and handling redirects safely.

### Case log entry

- `id`, `case_id`, `actor_id`, `action`, `occurred_at`, affected subject/reference, and structured details required to explain the action.
- Relationships: belongs to one case; immutable after append.
- Validation: records all actions listed by FR-031, including item views and downloads. Each export includes a CSV representation. Closed cases retain the log. System audit records for the FR-032 administrative events are emitted in addition to this entity.

### Administrator settings

- Default hold type, notice template, unacknowledged and acknowledged reminder intervals, export retention days, destination network policy, and timestamps/actor for changes.
- Validation: default values match the spec (notified hold, 14-day unacknowledged reminder, 90-day acknowledged reminder, and 30-day export retention) unless configured by an administrator. Preservation usage is computed/reported per account.

## Lifecycle Summary

1. Adding a custodian creates an active case-custodian hold before any asynchronous notice work is queued; preservation eligibility checks active holds across all cases.
2. File overwrite/delete captures the pre-change snapshot while a custodian has any active hold.
3. Removing a custodian or closing a case releases only the affected case hold and appends a log entry.
4. When the last active hold releases, preservation records become eligible for the next scheduled cleanup. Normal trash/version expiry resumes on its own subsequent run.
5. Closing a case blocks mutations but leaves case history and completed exports accessible to authorized case members until their configured expiry.
