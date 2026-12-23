# Data Model: Data Rooms

All records are scoped by a numeric internal room ID. IDs exposed in URLs should be opaque where a public route is involved; visitor-facing endpoints must not reveal internal bidder group IDs or participant counts. Timestamps are stored in UTC. Room timezone is stored separately for schedule display and interpretation.

## Entities

### Room

- `id`: primary key.
- `source_file_id`: canonical Nextcloud file ID; unique across active rooms to enforce one room per folder.
- `source_owner_uid` / `source_mount_id`: source resolution context captured at creation when available; never the room creator's display path.
- `owner_uid`: current internal room owner.
- `name`: required display name.
- `timezone`: IANA timezone selected by the creator; defaults from the creator's account/instance.
- `opens_at`, `deadline_at`: UTC instants.
- `state`: `draft`, `open`, or `closed`.
- `current_nda_version_id`: current immutable NDA revision.
- `created_at`, `updated_at`, `closed_at`: lifecycle timestamps.

**Rules**: A room root is a folder, is not inside another room root, and is not already assigned. Resolve the folder through Nextcloud Files APIs at use time. Source loss or failed resolution denies visitor access. Deleting a room removes room-scoped app data but leaves the source folder/files unchanged.

### RoomTeamMember

- `room_id`, `user_uid`: composite identity.
- `role`: `admin`, `editor`, or `viewer`.
- `added_by_uid`, `added_at`.

**Rules**: Owner is also an administrator. Only an administrator can grant administrator/editor/viewer roles or transfer ownership; editors can change room structure order, and all team roles can read room content/activity and export the index/activity within the spec's permissions.

### NdaVersion

- `id`, `room_id`, `version_number`: unique per room.
- `text`: immutable accepted text.
- `created_by_uid`, `created_at`.

**Rules**: Updating NDA text creates a new version. Existing visitor acceptance never satisfies a newer current version.

### BidderGroup

- `id`, `room_id`, `name`, `created_at`, `created_by_uid`.
- `deleted_at`: nullable soft-delete marker used to revoke access immediately and retain referential integrity for activity until room cleanup.

**Rules**: At most the configured instance maximum (never above 50) per room. Names are visible to the deal team and members of that group only.

### Visitor

- `id`, `room_id`, `group_id`, `email_normalized`.
- `role`: `lead` or `member`.
- `invited_by_type`: `deal_team` or `visitor`.
- `invited_by_id`: internal UID or visitor ID, depending on inviter.
- `invited_at`, `accepted_at`, `removed_at`.

**Rules**: One email can belong to at most one group in a room. Group membership changes and removal take effect on the next request; removed entries cannot authenticate. Participants per group cannot exceed the configured instance limit (default 25); verify and reserve capacity atomically before inviting.

### EmailChallenge

- `id`, `room_id`, `visitor_id`, `email_normalized`.
- `code_hash`: one-time challenge hash; never store plaintext code.
- `created_at`, `expires_at`, `used_at`.
- `failed_attempts`, `locked_until`.

**Rules**: Six digits, ten-minute expiry, single use, and five incorrect attempts trigger a fifteen-minute pause for the address. The public endpoint uses generic response content for invited and uninvited addresses. Apply Nextcloud brute-force protection in addition to app challenge counters.

### VisitorSession

- `id`, `visitor_id`, `token_hash`, `created_at`, `expires_at`, `revoked_at`.

**Rules**: Store only a hash of a cryptographically random token. Session lifetime is absolute and limited to twelve hours. Revoke sessions when the visitor is removed, their group is deleted, or the room closes. Check current room/NDA/membership state on every content request.

### NdaAcceptance

- `id`, `visitor_id`, `nda_version_id`, `accepted_at`, `email_at_acceptance`.

**Rules**: Unique per visitor and NDA version. This record is shown to the deal team in room activity. Room content access requires acceptance of the current version.

### FolderGrant

- `id`, `room_id`, `group_id`, `folder_file_id`, `level`, `created_by_uid`, `created_at`.
- `level`: `view` or `download`.

**Rules**: Unique for `(group_id, folder_file_id)`. For a node, use the grant on the node or nearest ancestor with a grant; a deeper grant replaces the inherited level. No applicable grant means deny. Ancestor containers may be included as navigation scaffolding only when needed to reach a granted descendant; their ungranted children and metadata remain hidden.

### RoomNodeOrder

- `room_id`, `parent_file_id`, `child_file_id`, `position`, `updated_by_uid`, `updated_at`.

**Rules**: Unique for `(room_id, child_file_id)` and `(room_id, parent_file_id, position)`. Order records apply only to current children of the referenced parent; stale records are ignored/cleaned. Index numbers are recalculated from a traversal of the live source tree and this sibling order.

### ActivityEvent

- `id`, `room_id`, nullable `group_id`, nullable `visitor_id`.
- `event_type`: sign-in, NDA acceptance, document/page view, download, or room closure.
- `document_file_id`, nullable `document_index`, nullable `page_number`, nullable `duration_ms`.
- `occurred_at`, structured event details.

**Rules**: Append-only during room lifetime. Only deal-team roles can query/export activity. Visitors can never query the activity store. Room deletion removes this room-level history; instance audit entries follow instance retention.

### ActivityIntegration

- `room_id`: one integration per room.
- `url`, `secret_ciphertext`, `enabled`, `updated_by_uid`, `updated_at`.

**Rules**: Encrypt the secret using Nextcloud's supported app secret/encryption facilities. Validate destination URLs and use Nextcloud's HTTP client; do not follow redirects to unvalidated destinations.

### WebhookDelivery

- `id`, `room_id`, `activity_event_id`, `attempt_count`, `next_attempt_at`, `last_status`, `last_response_excerpt`, `delivered_at`, `failed_at`.

**Rules**: Retries do not exceed three attempts within thirty minutes. Store bounded response details, redact secrets, and never block persistence or user actions on delivery. Each event has a stable ID for receiver-side deduplication.

### InstanceSettings

Stored through Nextcloud app configuration rather than room tables:

- enabled-by-default state/feature availability, creator group allowlist (empty means all accounts), default watermark template, default participant limit (25), maximum groups (default 50), invitation sender name.

**Rules**: Administrator changes emit the instance audit event. The app ships disabled on initial installation; feature-level settings are checked even after the app is enabled.

## Relationships

- One `Room` has one source folder and many team members, NDA versions, bidder groups, grants, index-order rows, activity events, and webhook deliveries.
- One `BidderGroup` belongs to one room and has visitors and folder grants.
- One `Visitor` belongs to one bidder group and room; has challenges, sessions, NDA acceptances, and attributable events.
- One `ActivityIntegration` belongs to one room; each `WebhookDelivery` references one persisted `ActivityEvent`.
