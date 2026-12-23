# Data Model: Data Rooms

The app owns room metadata and visitor state. File bytes, names, sizes, and current file metadata remain in Nextcloud storage and are resolved through filesystem node APIs. IDs below are app database primary keys unless marked as Nextcloud IDs.

## Entities

### Room

One room references one existing source folder.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `name` | string | Required, trimmed, non-empty |
| `source_file_id` | integer | Nextcloud file ID; unique among active rooms |
| `source_storage_id` | string | Used with file ID when resolving the node |
| `owner_uid` | string | Internal Nextcloud account that owns the room |
| `state` | enum | `draft`, `open`, or `closed` |
| `schedule_override` | enum | `none`, `open`, or `closed`; records an explicit manual state change |
| `opens_at`, `closes_at` | nullable UTC datetime | `closes_at` must be later than `opens_at` when both are set |
| `owner_timezone` | string | Valid IANA time zone used to interpret schedule input |
| `nda_content` | text | Current NDA body |
| `nda_version` | string | Changes whenever NDA content changes; acceptance binds to this value |
| `watermark_template` | nullable string | Room override; otherwise instance default |
| `created_at`, `updated_at` | UTC datetime | Required |
| `deleted_at` | nullable UTC datetime | Tombstone while access is revoked and cleanup is applied |

The effective state is `closed` for a manual close or at/after `closes_at`; otherwise a manual open overrides a future `opens_at`, followed by the scheduled state (`draft` before `opens_at`, then `open`). Reopening after an expired closing deadline requires the administrator to extend or clear that deadline as part of reopening. Background jobs persist scheduled transitions and emit audit/activity events, while request-time checks enforce the effective state even if jobs are delayed. Deleting a room revokes access immediately and removes its sessions and room data while preserving the source folder. The instance audit deletion event remains.

### DealTeamMember

| Field | Type | Rules |
|---|---|---|
| `room_id` | integer | References Room |
| `user_uid` | string | Internal Nextcloud account |
| `role` | enum | `admin`, `editor`, `viewer` |
| `added_by_uid` | string | Actor that assigned the role |
| `created_at` | UTC datetime | Required |

Unique key: (`room_id`, `user_uid`). The owner is an administrator. Ownership transfer requires the target to be a current room administrator. Removing the owner requires transfer first.

### BidderGroup

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `room_id` | integer | References Room |
| `name` | string | Required; unique within the room |
| `participant_limit` | integer | Positive; initialized from instance default (25) |
| `created_at` | UTC datetime | Required |

At most 50 groups per room, regardless of a lower instance-configured maximum. Group names are returned only to that group and the deal team.

### Visitor / Participant

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `group_id` | integer | References BidderGroup |
| `email_normalized` | string | Lowercase/trimmed address used for membership and rate limiting; unique within room |
| `role` | enum | `lead` or `member` |
| `invited_by_uid` | nullable string | Internal inviter UID; null for a bidder lead invitation |
| `invited_by_participant_id` | nullable integer | Bidder lead inviter; mutually exclusive with internal inviter |
| `status` | enum | `invited`, `active`, or `removed` |
| `invited_at`, `created_at`, `updated_at` | UTC datetime | Required where applicable |

The visitor's group is a single group. A lead may only add, change, or remove participants in their own group. Active and invited participants count against the group limit.

### FolderGrant

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `group_id` | integer | References BidderGroup |
| `folder_file_id` | integer | Nextcloud folder node ID beneath the room root |
| `permission` | enum | `view` or `download` |
| `changed_by_uid` | string | Internal administrator UID |
| `updated_at` | UTC datetime | Required |

Unique key: (`group_id`, `folder_file_id`). Resolve by walking from the requested node's parent toward the room root and using the nearest explicit grant. A more specific grant replaces the inherited value. No matching grant means deny. A grant cannot reference a node outside the room root.

### RoomOrderEntry

| Field | Type | Rules |
|---|---|---|
| `room_id` | integer | References Room |
| `node_file_id` | integer | Existing file or folder node beneath the room root |
| `parent_file_id` | integer | Null for room root children; otherwise a folder ID |
| `position` | integer | Non-negative order within a parent |
| `updated_by_uid` | string | Internal editor UID |

Unique key: (`room_id`, `node_file_id`). Index (`room_id`, `parent_file_id`, `position`) for ordered traversal. Missing entries use Nextcloud's natural child order until explicitly organized. Index numbers are assigned after visibility pruning, so hidden entries create no gaps.

### VisitorCodeChallenge

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `room_id` | integer | References Room |
| `email_normalized` | string | Address requested for the code |
| `code_hash` | string | One-way hash; plaintext code is never persisted |
| `expires_at` | UTC datetime | Ten minutes after issue |
| `consumed_at` | nullable UTC datetime | Set atomically on successful use |
| `created_at` | UTC datetime | Required |

### VisitorAddressLimit

| Field | Type | Rules |
|---|---|---|
| `room_id` | integer | References Room |
| `email_normalized` | string | Rate-limit key |
| `failure_count` | integer | Reset after lockout window |
| `locked_until` | nullable UTC datetime | Set to 15 minutes after fifth wrong code |
| `updated_at` | UTC datetime | Required |

Apply Nextcloud request/IP brute-force protection in addition to this address key. Code request responses do not disclose whether an address is invited.

### VisitorSession

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `participant_id` | integer | References Visitor |
| `token_hash` | string | Hash of opaque random browser token; unique |
| `created_at`, `expires_at` | UTC datetime | Expiry no later than 12 hours after creation |
| `revoked_at` | nullable UTC datetime | Set on closure, removal, group deletion, or room deletion |

### NDAAcceptance

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `participant_id` | integer | References Visitor |
| `nda_version` | string | Must equal Room's current version for document access |
| `accepted_at` | UTC datetime | Required |
| `visitor_address` | string | Address associated with the visitor at acceptance |

Unique key: (`participant_id`, `nda_version`). Changing the room NDA creates a new version and blocks access until accepted.

### RoomActivityEvent

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `room_id` | integer | References Room |
| `participant_id` | nullable integer | Visitor actor, where applicable |
| `group_id` | nullable integer | Visitor group, where applicable |
| `event_type` | enum | Sign-in, NDA acceptance, document/page view, download, room closure |
| `node_file_id` | nullable integer | Current file ID for document/page events |
| `page_number` | nullable integer | Positive for page-view events |
| `occurred_at` | UTC datetime | Required |
| `duration_ms` | nullable integer | Non-negative; time spent derived from viewer page/session events |

Index by (`room_id`, `occurred_at`) and by (`room_id`, `participant_id`, `occurred_at`) for activity views and CSV export. Visitors cannot query this entity.

### ActivityWebhook / WebhookDelivery

`ActivityWebhook` is unique per room and stores the normalized HTTP(S) endpoint, optional encrypted signing secret, enabled event types, creator, and update time. Reject embedded URL credentials. Secret material must use Nextcloud crypto services.

`WebhookDelivery` stores the activity event ID, serialized event payload, attempt count, next attempt, terminal status, last HTTP status, a bounded sanitized response summary, and timestamps. Retry no more than three times within 30 minutes. Do not persist or expose response headers that may contain credentials.

### InstanceSettings

Stored through app configuration rather than a relational entity: feature enabled (default false), permitted account groups (default all accounts), default watermark, participant limit (default 25), maximum bidder groups (default 50, hard cap 50), and code sender display name. Changes emit instance audit events.

## Relationship Summary

```text
Room 1──* DealTeamMember
Room 1──* BidderGroup 1──* Visitor 1──* VisitorSession
                    │       ├──* NDAAcceptance
                    │       └──* RoomActivityEvent
                    └──* FolderGrant
Room 1──* RoomOrderEntry
Room 1──1 ActivityWebhook 1──* WebhookDelivery
Room 1──* RoomActivityEvent
```
