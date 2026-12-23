# Data Model: History Import into an Existing Organization

This model describes durable lifecycle and mapping data. Converted message payloads and archive bytes live in controlled staging storage rather than a single database field. All persistent records are scoped to the destination `Realm`; every view and worker lookup must enforce that scope.

## HistoryImport

One import attempt into one existing organization.

| Field | Type / meaning | Validation and behavior |
|-------|----------------|-------------------------|
| `realm` | Foreign key to `Realm` | Required; the realm is never created by this feature. |
| `source` | Enum: Slack, Mattermost, Microsoft Teams | Required and immutable after archive processing starts. |
| `created_by` | Foreign key to `UserProfile` | Required; same realm. |
| `approved_by` | Nullable foreign key to `UserProfile` | Required for non-owner submissions that proceed; must be an owner in the same realm. |
| `status` | Enum: draft, previewing, awaiting_approval, approved, scheduled, processing, completed, failed, declined, cancelled | Transitions are validated by lifecycle actions; terminal states cannot be restarted. |
| `phase` | Nullable enum: archive, conversion, file_retrieval, writing, finalizing | Present while processing; drives status UI. |
| `archive_kind` | Enum: uploaded archive or HTTPS link | Required before preview. |
| `archive_reference` | Opaque staged object/path or encrypted HTTPS link reference | Never returned in status payloads; temporary files and encrypted link data are cleaned after terminal retention. |
| `archive_sha256` | Fixed-length digest | Required when preview is ready; used to detect changed input and validate refreshed links. |
| `encrypted_source_credentials` | Nullable encrypted secret payload | Never serialized to clients/events/logs; clear when no further import work needs it and at terminal state. |
| `preview` | JSON snapshot of counts, date range, merge candidates, and estimates | Generated from the identified archive; refresh when source data changes. Exclusions are stored separately. |
| `previewed_at` | Nullable timestamp | Set on successful preview. |
| `submitted_at` | Nullable timestamp | Set when the creator submits the reviewed preview. |
| `approved_at` | Nullable timestamp | Set for owner approval; owner-created imports record approval as immediate. |
| `declined_by`, `declined_at` | Nullable user and timestamp | Set on owner decline. |
| `scheduled_start` | Nullable timestamp | Null means start as soon as approval is complete. Must be in the future when set. |
| `started_at`, `completed_at`, `failed_at`, `cancelled_at` | Nullable timestamps | Set once at the matching transition. |
| `cancelled_by` | Nullable foreign key to `UserProfile` | Set when cancelled before start. |
| `checkpoint` | Nullable phase-specific cursor | Durable worker resume point; update with each completed bounded batch. |
| `progress_counts` | JSON counts by phase | Monotonic counts for archive records, converted messages, files, and written messages. |
| `result_summary` | Nullable JSON summary | Created/matched users and channels, written messages/files, and unavailable files. No credentials. |
| `failure_code` | Nullable internal reason code | Safe for UI display; detailed exception data stays in server logs with secrets redacted. |
| `created_at`, `updated_at` | Timestamps | Set by server; used for history ordering and stale-job cleanup. |

**Indexes/constraints**: index `(realm, created_at)` and `(status, scheduled_start)`; foreign-key references use realm validation in actions. A conditional constraint or atomic claim protects against two workers starting the same scheduled import.

## HistoryImportChannel

One source channel's reviewed mapping and membership decision.

| Field | Type / meaning | Validation and behavior |
|-------|----------------|-------------------------|
| `history_import` | Foreign key to `HistoryImport` | Required. |
| `source_channel_id` | Source-stable identifier | Unique within an import; source channel name alone is not a stable key. |
| `source_name` | Original channel name | Required; preserves case and original display form. |
| `source_description` | Nullable text | Used only for a newly created channel. |
| `source_privacy` | Source privacy classification | Maps to a supported Zulip privacy mode when creating a channel. |
| `target_stream` | Nullable foreign key to `Stream` | Set to case-insensitive name match or created channel; must belong to the import realm. |
| `excluded` | Boolean | Excluded channel and all associated messages/files/reactions are omitted. |
| `source_member_ids` | Staged membership reference/list | Only current source members are subscribed; former members are excluded. |
| `preview_action` | Enum: create, merge, excluded | Recomputed if target mappings become invalid before writing. |

**Constraint**: unique `(history_import, source_channel_id)`.

## HistoryImportPerson

One source identity and its Zulip account resolution.

| Field | Type / meaning | Validation and behavior |
|-------|----------------|-------------------------|
| `history_import` | Foreign key to `HistoryImport` | Required. |
| `source_person_id` | Source-stable identifier | Unique within an import. |
| `source_email` | Nullable source real email | Match against target real email case-insensitively when present and valid. |
| `source_name`, `source_avatar`, `source_timezone` | Nullable source profile attributes | Applied only to a new account. |
| `source_role` | Source role value | Mapped using the per-source role table in the feature specification. |
| `source_is_active` | Boolean | Inactive/deleted source people map to deactivated Zulip accounts, including matched accounts; import never reactivates an existing deactivated account. |
| `target_user` | Nullable foreign key to `UserProfile` | Must belong to the target realm; null before account creation/resolution. |
| `resolution` | Enum: matched, create, unresolved | Preview uses matched/create counts; unresolved blocks submission until resolved or excluded by policy. Created accounts have no password and send no invitation email. |

**Constraint**: unique `(history_import, source_person_id)`; no global unique email constraint is added by this feature.

## HistoryImportMessage

Idempotency and target reference for one source message. The full body remains in staged conversion data until written.

| Field | Type / meaning | Validation and behavior |
|-------|----------------|-------------------------|
| `history_import` | Foreign key to `HistoryImport` | Required. |
| `source_message_id` | Source-stable message identifier | Unique within an import; used to skip already committed writes on retry. |
| `source_channel` | Nullable foreign key to `HistoryImportChannel` | Null for direct/group messages; excluded channel messages never get written. |
| `target_message` | Nullable foreign key to `Message` | Set after successful write; same realm recipient and mapped author. |
| `source_sent_at` | Timestamp | Required; target `Message.date_sent` preserves this value. |
| `source_thread_id` | Nullable source thread identifier | Maps to topic; non-threaded content uses a source-specific imported-history topic. |
| `write_state` | Enum: staged, written, skipped | Allows bounded progress and safe retry. |

**Constraint**: unique `(history_import, source_message_id)` and an index for `(history_import, write_state, source_sent_at)` to page through work in source time order.

## HistoryImportFile

One attachment download and target upload outcome.

| Field | Type / meaning | Validation and behavior |
|-------|----------------|-------------------------|
| `history_import` | Foreign key to `HistoryImport` | Required. |
| `source_file_id` | Source-stable identifier or normalized reference key | Unique within an import to avoid duplicate downloads. |
| `source_url` | Original file URL | Validated as an allowed HTTP(S) source reference; retained for message fallback. |
| `target_attachment` | Nullable foreign key to `Attachment` | Set after successful storage and message association. |
| `status` | Enum: pending, downloading, stored, unavailable | Per-file result, independent of overall import success. |
| `attempt_count`, `last_error_code` | Retry metadata | Bounded retry policy; no token or signed query string in error text. |

**Constraint**: unique `(history_import, source_file_id)`.

## Relationships and lifecycle

- A `Realm` has many imports. An import references its creator and optional approver and owns channel, person, message, and file mapping rows.
- Source mappings are snapshots used for preview and must be checked again immediately before writing. Target channel/account references cannot cross realm boundaries.
- A submitted non-owner import transitions to `awaiting_approval`; owner approval moves it to `approved` or `scheduled`; owner-submitted imports skip approval. Declined/cancelled imports are terminal. Due approved/scheduled imports atomically transition to `processing`; successful finalization moves to `completed`, and unrecoverable processing errors move to `failed` with partial results retained.
- Exclusions can change only before submission. Archive URL refresh can occur before processing; it preserves preview/approval/schedule only when the fetched archive digest matches the previewed digest.
- No successful import is rolled back. A batch transaction commits target messages and their `HistoryImportMessage` mappings together so redelivery does not duplicate content.
