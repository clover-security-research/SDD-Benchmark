# Data Model: History Import

This is a logical model for the implementation. Field types and exact Django model boundaries are implementation details; records are always scoped to the destination realm.

## HistoryImport

Represents one import request into one existing organization.

| Field | Meaning / validation |
|---|---|
| `id` | Stable import identifier. |
| `realm_id` | Required target organization; cannot be changed after creation. |
| `source_type` | `slack`, `mattermost`, or `microsoft_teams`. |
| `status` | `draft`, `preparing`, `ready`, `awaiting_approval`, `approved`, `scheduled`, `running`, `completed`, `failed`, `declined`, or `cancelled`. Only allowed lifecycle transitions are accepted. |
| `created_by_id` | User who created the import; retained for attribution if deactivated later. |
| `created_at`, `submitted_at`, `approved_at`, `started_at`, `finished_at` | Lifecycle timestamps; nullable until the relevant event. |
| `approver_id`, `decision_at`, `decision` | Owner decision; `approver_id` is set only by an owner, and decision is `approved` or `declined`. |
| `scheduled_at` | Optional timezone-aware start time. Cannot be in the past when set or moved. |
| `archive_kind` | Uploaded archive or HTTPS archive link. |
| `archive_reference` | Private storage reference or link metadata. Never returned in list/preview responses. |
| `archive_fingerprint` | Content digest used to bind a replacement signed URL to the reviewed archive. |
| `encrypted_source_credentials` | Authenticated encrypted source credentials; excluded from API responses, events, audit, and logs; cleared at terminal status. |
| `preview` | Counts, date range, channel/account summaries, and parser version tied to the archive fingerprint. |
| `progress` | Current phase (`archive_transfer`, `conversion`, `file_retrieval`, `writing_history`) and phase counts. |
| `outcome` | Final channel/account/message/file counts and per-file failures. |
| `failure_code`, `failure_summary` | Safe, user-facing failure detail; no URLs, tokens, or sensitive remote response bodies. |
| `version` | Optimistic/concurrency version for edits and transitions; prevents simultaneous approval, cancellation, or schedule changes from overwriting each other. |

**Relationships**: belongs to one `Realm`; references the creator and optional approver; owns source channel/person mappings, per-object import checkpoints, and attachment outcomes. Lifecycle changes create related `RealmAuditLog` entries.

## Source archive and credentials

The archive and source access credentials are import-owned inputs, not organization configuration. An upload is subject to the existing upload cap. An HTTPS URL may reference an archive larger than that cap and is fetched to private temporary storage. Source credentials are encrypted at rest and available only to the worker while needed. A replacement link is accepted only before `running`; if its fetched content fingerprint matches, the saved preview, approval, and schedule remain valid. If the fingerprint differs, invalidate the preview and require a new review and submission.

Archive validation fails the preparation/run if the source cannot be read or parsed. Expired links can be replaced before execution. A failed archive transfer or corrupt archive is a failed import, never a successful partial import.

## ImportPreview

The reviewed, immutable snapshot of the expected destination changes, generated from one archive fingerprint and parser version.

| Field | Meaning / validation |
|---|---|
| `channel_merge_count`, `channel_create_count` | Counts after channel-name matching without regard to case. |
| `people_match_count`, `people_create_count`, `unresolved_people_count` | Counts after matching source email to Zulip real email case-insensitively. Submission requires zero unresolved people. |
| `message_count`, `file_count`, `date_range_start`, `date_range_end` | Estimated import volume and source time range. |
| `channel_mappings` | Source channel identity/name, destination channel if matched, proposed create/merge action, and source privacy/description. |
| `person_mappings` | Source identity/email, destination account if matched, proposed new account, role mapping, and active status. Do not expose raw credentials. |
| `excluded_source_channel_ids` | Source channels excluded by the manager; selection must be a subset of preview channel IDs. |
| `archive_fingerprint`, `parser_version`, `created_at` | Inputs that make the preview reproducible and reviewable. |

Once submitted, the mapping and exclusion snapshot is the input to the run. If destination changes make a mapping invalid before execution, the job must stop for a fresh preview rather than silently changing the approved result.

## SourcePersonMapping

Maps one source account to an existing or newly created Zulip account.

| Field | Meaning / validation |
|---|---|
| `source_person_id` | Stable identifier from source data, unique within an import. |
| `source_email` | Required usable email for submission; matching uses case-insensitive comparison with `UserProfile.delivery_email`/real email. |
| `destination_user_id` | Existing matched or created account. |
| `mapped_role` | Destination role using the source-specific mapping from FR-015. A matched account's role is raised only if mapped source role is higher. |
| `source_active` | Whether the source identity is active. Inactive identities are deactivated; an already-deactivated Zulip account is never reactivated. |
| `identity_details` | Source display name, avatar, and timezone for new accounts. Matched account values remain unchanged. |

New accounts have no password and receive no invitation email; their ability to authenticate follows the destination organization's current authentication settings. Active source users create active accounts only if no matching destination account is already deactivated.

## SourceChannelMapping

Maps one source channel to an existing or new Zulip channel.

| Field | Meaning / validation |
|---|---|
| `source_channel_id`, `source_name` | Stable source identity and display name; unique within an import. |
| `destination_channel_id` | Existing channel matched case-insensitively or channel created by this import. |
| `action` | `merge`, `create`, or `exclude`. |
| `source_description`, `source_privacy` | Applied only when creating a channel. Existing channel settings are preserved on merge. |
| `current_source_member_ids` | Source users to subscribe after mapping; former members are omitted. |

Excluded channels contribute no messages, files, custom channel metadata, or membership changes.

## Imported object checkpoint

Provides idempotence and source-to-destination identity for resumable batches.

| Field | Meaning / validation |
|---|---|
| `import_id` | Owning import. |
| `object_type` | User, channel, message, direct-message conversation, reaction, emoji, or attachment reference. |
| `source_object_id` | Stable source identifier, unique with import and object type. |
| `destination_object_id` | Destination row identifier when applicable. |
| `state` | `pending`, `applied`, `skipped`, or `failed`; transition and retry rules prevent duplicate effects. |

Each successfully written message has a unique checkpoint before the worker advances its source cursor. Re-delivered work can skip completed source objects safely.

## Attachment outcome

Tracks each attachment independently from import success.

| Field | Meaning / validation |
|---|---|
| `source_file_id`, `source_url` | Source reference needed for download; URL is protected and never included in broad status output. |
| `destination_attachment_id` | Zulip copy when retrieved and stored. |
| `attempt_count`, `state` | Bounded retries; `stored`, `unavailable`, or `excluded`. |
| `failure_summary` | Sanitized cause and source link fallback for the final report. |

Retrievable files are stored through Zulip's configured upload backend and attributed to the mapped sender. An unavailable file does not fail the import; its original link remains on the message and the failure appears in the outcome summary.

## Lifecycle audit entry

Use organization audit history for creation, submission, approval/decline, start, completion, failure, and cancellation. Each `RealmAuditLog` entry identifies the realm, actor when applicable, event time, import ID, status transition, and summary counts available at that point. Tokens, archive URLs, and message content are excluded. The existing `REALM_IMPORTED` event remains reserved for full-realm import.

## Lifecycle transitions

```text
draft -> preparing -> ready
ready -> awaiting_approval -> approved -> scheduled -> running -> completed
ready -> approved -> scheduled -> running -> completed
awaiting_approval -> declined
draft | preparing | ready | awaiting_approval -> cancelled (creator or owner, per authorization)
approved | scheduled -> cancelled (owner only)
preparing | running -> failed
```

For immediate starts, the approved state queues work and transitions to `running` when the worker claims it. A scheduled import retains `scheduled` until due. `completed`, `failed`, `declined`, and `cancelled` are terminal. An import in `running` cannot be cancelled or represented as cancelled.
