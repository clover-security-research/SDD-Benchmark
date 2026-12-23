# Data Model: Data Rooms

The app stores room metadata and permissions separately from Files. File content remains in its existing storage. Table names below use the `dr_` prefix conceptually; implementation should follow the Nextcloud app table naming and migration conventions.

## Entities

### Room

- `id`: internal primary key.
- `public_id`: random, unguessable room URL identifier; it is a routing identifier and is not sufficient to authenticate a visitor. Do not expose the database key on public routes.
- `name`: room display name.
- `source_user_id`, `source_file_id`: account/mount context and source folder ID.
- `owner_user_id`: current internal owner; owner is also a room admin.
- `state`: `draft`, `open`, or `closed`.
- `time_zone`: IANA timezone used to interpret configured wall-clock dates.
- `opens_at_utc`, `deadline_at_utc`: nullable scheduled instants.
- `current_nda_version_id`: current immutable NDA version, nullable until configured.
- `watermark_template`: text with supported placeholders `{email}`, `{group}`, `{datetime}`, `{room}`.
- `created_at`, `updated_at`: UTC timestamps.

**Rules**: `source_file_id` is unique across rooms. Only folder nodes can be sources. At creation, reject a source folder that is already inside another room or that contains another room source; re-check this invariant before serving/reconciling contents so later file moves cannot expose nested rooms. The source node must be resolvable and openable in the source account's mount context at creation. Ownership transfer does not change the source context; if the node becomes unavailable in that context, fail closed until access is restored through Files permissions. The owner must exist and remain a room admin. The source tree is never modified by room deletion.

### Deal team membership

- `id`, `room_id`, `user_id`.
- `role`: `admin`, `editor`, or `viewer`.
- `created_at`, `created_by_user_id`.

**Rules**: Unique `(room_id, user_id)`. Ownership transfer requires an existing or simultaneously promoted room admin; the prior owner remains a room member unless explicitly removed.

### Bidder group

- `id`, `room_id`, `name`.
- `created_at`, `created_by_user_id`, `deleted_at` (nullable).

**Rules**: A room can have at most the current instance-configured maximum, default 50. Group names are unique within a room after normalization. Only the deal team and members of that group may see its name. Removing a group revokes its visitors' sessions and grants.

### Visitor participant

- `id`, `room_id`, `group_id`.
- `email`, `normalized_email`.
- `role`: `lead` or `member`.
- `invited_by_type`: `deal_team` or `visitor`.
- `invited_by_user_id`, `invited_by_visitor_id`: one is populated according to inviter type.
- `invited_at`, `removed_at` (nullable).

**Rules**: A normalized email can belong to only one group in a room. Enforce the configured participant limit (default 25) transactionally when inviting. A bidder lead can manage only their own group. Visitors see only non-removed participants in their group. Reassigning a participant invalidates old sessions and requires fresh authorization under the new group.

### Folder grant

- `id`, `room_id`, `group_id`, `folder_file_id`.
- `permission`: `view` or `download`.
- `created_at`, `created_by_user_id`, `updated_at`.

**Rules**: Unique `(group_id, folder_file_id)`. A grant applies to descendant nodes. The closest granted ancestor determines the effective permission; a more-specific grant replaces the inherited one. No grant on the node or any ancestor means denied. Removing a grant causes descendants to inherit from their next closest granted ancestor, if any. If an authorized subtree sits below ungranted ancestors, visitors see the granted subtree as a root and do not see ungranted ancestor names. Every read path resolves this rule server-side.

### Visitor sign-in code and attempt state

Code record fields:

- `id`, `room_id`, `normalized_email`, `code_hash`.
- `expires_at`, `consumed_at` (nullable), `created_at`.

Attempt state fields:

- `room_id`, `normalized_email`, `failed_attempt_count`, `window_started_at`, `locked_until` (nullable), `updated_at`.

**Rules**: Codes are cryptographically random six-digit values, stored only as keyed hashes, expire after ten minutes, and are consumed once. Five incorrect checks pause the address for fifteen minutes. Requesting codes returns the same public confirmation whether or not an invitation exists. Old code records and attempt state are periodically cleaned up.

### Visitor session

- `id`, `visitor_id`, `room_id`, `session_token_hash`.
- `created_at`, `expires_at`, `revoked_at` (nullable), `last_seen_at`.

**Rules**: Session lifetime is twelve hours. The browser receives only an opaque random token in a `Secure`, `HttpOnly`, `SameSite=Lax` cookie. Every use revalidates room state, participant membership, revocation, expiration, and current NDA acceptance. Closing the room, removing a participant, or deleting the group revokes sessions immediately.

### NDA version and acceptance

NDA version:

- `id`, `room_id`, `version_number`, `body`, `created_by_user_id`, `created_at`.

Acceptance:

- `id`, `room_id`, `visitor_id`, `nda_version_id`.
- `accepted_at`, `visitor_email_snapshot`.

**Rules**: NDA version rows are immutable. Acceptance is unique per `(visitor_id, nda_version_id)` and records the address and time. Access to room documents requires acceptance of the current version. A new current version forces acceptance again without deleting historical records.

### Room index entry

- `id`, `room_id`, `node_file_id`, `parent_file_id`.
- `node_type`: `folder` or `file`.
- `sibling_position`, `name_snapshot`, `size_snapshot`, `uploaded_at_snapshot` (nullable), `etag_snapshot`.
- `index_generation`, `updated_at`.

**Rules**: Unique `(room_id, node_file_id)`. Entries represent current accessible descendants of the source folder. Index citations are derived by deterministic depth-first traversal ordered by `sibling_position`; the number is not stored as durable identity and changes after reorder or tree change. Folders and files receive citations. Index exports expose only file metadata and paths permitted by the visitor's effective group grant. Page counts are omitted.

`uploaded_at_snapshot` comes from the Files node's `FileInfo::getUploadTime()`. If the source storage does not provide an upload time, expose the date as unavailable instead of substituting last-modified time.

### Activity event

- `id`, `room_id`, `event_type`.
- `visitor_id`, `group_id`, `node_file_id`, `index_number`: nullable when not applicable.
- `occurred_at_utc`, `duration_ms`: nullable for non-view events.
- `metadata`: bounded event-specific fields with no code/session secrets.

**Rules**: Append-only. Event types include sign-in, NDA acceptance, document view, page view/time, download, and room closure. Deal-team roles may query room activity; visitor routes never expose it. CSV export applies the same room and role checks as the UI.

### Activity destination and delivery outbox

Destination:

- `room_id` (one destination per room), `url`, `encrypted_secret` (nullable), `updated_by_user_id`, `updated_at`.

Delivery outbox:

- `id`, `room_id`, `activity_event_id`, `payload_snapshot`, `state`, `attempt_count`.
- `next_attempt_at`, `last_http_status`, `last_response_excerpt`, `last_error`, `created_at`, `delivered_at`.

**Rules**: Encrypt the shared secret with Nextcloud's crypto API. Queue delivery from the committed activity event so retries use an immutable payload. When a secret is configured, sign requests with HMAC-SHA256 and a timestamp; do not follow redirects. Bound response size and request time. Feature-scoped destination validation allows organization-private endpoints while rejecting loopback, link-local, and metadata addresses and pinning DNS results for the connection.

### Instance settings

Store through `IAppConfig`:

- Feature enabled (default `false`).
- Room-creation eligibility (default all accounts; otherwise configured group IDs).
- Default watermark template.
- Default participant limit (25) and maximum bidder groups (50).
- Visitor code sender name.

Settings writes emit an admin audit event. Changes affect newly created rooms except limits, which are enforced against the configured current maximum during subsequent invitations/group creation.

## State transitions

### Room

| Current | Action or condition | Next | Side effects |
|---------|--------------------|------|--------------|
| Draft | Authorized admin opens now or scheduled opening arrives | Open | Record audit event; visitor access is available only to invited, NDA-accepted participants. |
| Draft | Authorized admin closes | Closed | Record audit and activity events. |
| Open | Authorized admin closes or deadline arrives | Closed | Revoke effective visitor access immediately; emit closure event and queue configured destination delivery. |
| Closed | Authorized admin reopens | Open | Re-enable only still-invited, still-member visitors who have accepted the current NDA. |
| Any | Authorized admin deletes | Deleted | Audit deletion, then delete room app data, grants, groups, participants, sessions, codes, activity and pending deliveries; preserve source Files node. |

### Visitor access

`Invited → Code requested → Authenticated session → Current NDA accepted → Document access`

Any of these conditions blocks document access immediately: code expired/reused; address locked; session expired/revoked; visitor removed or moved; group removed; room not open; current NDA not accepted; source node unavailable; or no effective group grant. A new NDA version moves an already authenticated visitor back to the acceptance gate without requiring a new code.

## Index refresh and rendering cache

- Reconcile indexed descendants when source folder contents, names, etags, or order change; remove missing nodes and their grants/index entries as appropriate.
- Recompute citation numbers from the current ordered tree after every successful reconciliation or manual reorder.
- Render cache identity includes source file ID and etag, page number, watermark template version, visitor ID, room ID, and conversion format.
- Authorize before cache lookup and set private/no-store response headers for visitor-specific content. Invalidate relevant entries after visitor/group removal, room deletion, file update, grant change, or watermark template change.
- Cache failures or missing conversion tools never fall back to an unwatermarked file or standard preview URL.
