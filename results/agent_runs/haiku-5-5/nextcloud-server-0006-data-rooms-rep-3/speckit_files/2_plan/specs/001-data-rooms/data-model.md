# Data Model: Data Rooms

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables use the `data_rooms_` prefix and the app's Migration classes. IDs are auto-increment integers unless noted. Timestamps are Unix seconds (`bigint`). Secrets are stored hashed or encrypted (see Security notes). Field names are proposed for the first migration and may be adjusted in review.

## Entities

### Room (`data_rooms_rooms`)

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `name` | string(255) | Shown to deal team and visitors |
| `folder_file_id` | bigint, indexed, unique among non-deleted rooms | Room root, tracked by identity (FR-001, edge case on rename or move) |
| `owner_uid` | string(64) | Room owner. Room keeps working if the account is disabled (FR-006) |
| `state` | smallint | `0` Draft, `1` Open, `2` Closed (FR-003) |
| `opens_at` | bigint nullable | Scheduled opening; null = manual |
| `bid_deadline` | bigint nullable | Scheduled closing; null = manual. Stored in the owner's time zone (spec Assumptions) |
| `time_zone` | string(64) | Owner's time zone at save, used for the visitor label |
| `token_hash` | string(128), unique | Hash of the room entry token. The token itself is shown once on creation or rotation |
| `nda_text` | text | Current NDA |
| `nda_version` | int | Increments when `nda_text` changes (FR-017) |
| `watermark_template` | string(500) nullable | Overrides the instance default. Placeholders `{email}`, `{group}`, `{datetime}`, `{room}` (FR-026) |
| `created_at`, `updated_at` | bigint | |
| `closed_at`, `reopened_at` | bigint nullable | Set by lifecycle changes |

**Validation**: `name` non-empty and at most 255 characters. `folder_file_id` must be a folder the creator can open (FR-001). A folder is refused when it is inside, or contains, an existing room root (FR-002), checked by path prefix against the other rooms' current paths and by ancestor file IDs. The check runs before the room row is written.

**State transitions**:

```text
Draft --open (manual or opens_at)--> Open
Open --close (manual or bid_deadline)--> Closed     [ends all visitor sessions, FR-007]
Closed --reopen (room admin)--> Open
Draft --delete--> (removed; folder kept, FR-005)
Open --delete--> (removed; folder kept, FR-005)
```

A Closed room refuses downloads (spec edge case). It still shows the "Room closed" page to visitors.

### Room Member (`data_rooms_members`)

Internal deal-team accounts (FR-004).

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room | |
| `uid` | string(64) | Internal Nextcloud account |
| `role` | smallint | `0` admin, `1` editor, `2` viewer. Owner is the room's `owner_uid` |
| `added_by` | string(64) | Audited (FR-036) |
| `created_at` | bigint | |

**Unique**: (`room_id`, `uid`).

**Rules**: a viewer cannot change documents, grants or members (User Story 1). Ownership hand-over changes `owner_uid` to another admin (FR-004).

### Bidder Group (`data_rooms_groups`)

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room | |
| `name` | string(255) | Visible only to the deal team and to the group (FR-008) |
| `participant_limit` | int nullable | Null = instance default 25 (FR-022) |
| `created_at`, `deleted_at` | bigint | Deletion ends sessions at once (spec edge case) |

**Validation**: at most 50 groups per room (FR-008, instance setting). Name non-empty.

### Visitor (`data_rooms_visitors`)

External participant. One row per (room, email). An address is in at most one group per room (FR-013).

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room | |
| `group_id` | int FK → Bidder Group | |
| `email` | string(320) | Lower-cased, trimmed. Identity of the visitor |
| `role` | smallint | `0` member, `1` lead (FR-020) |
| `invited_by` | string(64) | Deal-team uid or lead's visitor id (FR-024) |
| `invited_by_visitor_id` | int nullable FK → Visitor | Set when a lead invites |
| `removed_at` | bigint nullable | Removal ends access at once (FR-018) |
| `created_at` | bigint | |

**Unique**: (`room_id`, `email`) (FR-013).

**Rules**:
- Every group keeps at least one lead (FR-023). Demoting the last lead is refused in the same transaction.
- Group participant count (non-removed visitors) must stay under the limit (FR-022).

### NDA Acceptance (`data_rooms_nda_acceptances`)

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `visitor_id` | int FK → Visitor | |
| `nda_version` | int | Room NDA version accepted |
| `accepted_at` | bigint | |
| `ip` | string(64) | For the record |

**Rule**: the visitor may view documents only when the latest acceptance has `nda_version` equal to the room's current `nda_version` (FR-017).

### Folder Grant (`data_rooms_grants`)

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room | |
| `group_id` | int FK → Bidder Group | |
| `file_id` | bigint | A folder in the room (FR-009) |
| `level` | smallint | `1` View, `2` Download |
| `created_at`, `updated_at` | bigint | |

**Unique**: (`group_id`, `file_id`).

**Rules**: a grant applies to descendants unless a descendant has its own grant (FR-009). A file or folder with no grant on any ancestor inside the room is not visible to the group (FR-010). Grant changes are audited with old and new level (FR-036).

### Visitor Sign-in Code (`data_rooms_codes`)

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room | |
| `email` | string(320) | Only invited addresses receive a row (FR-016) |
| `code_hash` | string(128) | `IHasher` hash of the six-digit code |
| `expires_at` | bigint | Creation + 600 s (FR-014) |
| `used_at` | bigint nullable | Single use |
| `wrong_attempts` | int | Reset on success or on expiry |
| `created_at` | bigint | |

**Rules**: five wrong attempts for one (room, address) pause sign-in for 900 s (FR-015). The pause is recorded as `data_rooms_signin_pauses` rows or as a `paused_until` column on a per-address row (an implementation choice for slice 3). A new code request invalidates earlier unused codes for the same address; the earlier code stays valid only until its own expiry (spec edge case), so the implementation must choose this explicitly and record the decision in the slice-3 PR. The default in this plan is that earlier codes remain valid until their expiry.

### Visitor Session (`data_rooms_sessions`)

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room | |
| `visitor_id` | int FK → Visitor | |
| `token_hash` | string(128), unique | Hash of the session cookie value |
| `created_at` | bigint | |
| `expires_at` | bigint | Creation + 43200 s (12 hours, FR-018) |
| `revoked_at` | bigint nullable | Set on removal, group deletion, room close (FR-007), sign-out |

**Rules**: a session is valid only while the room is Open, the visitor is not removed, the visitor's group exists, and the NDA check passes (for viewing).

### Room Item (`data_rooms_items`)

One row per folder or document in the room, used for numbering and order (FR-030).

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room | |
| `file_id` | bigint | Folder or file in the room |
| `parent_item_id` | int nullable FK → Room Item | Null = room root |
| `position` | int | 1-based order among siblings |
| `is_folder` | bool | |
| `updated_at` | bigint | |

**Unique**: (`room_id`, `file_id`). **Index**: (`room_id`, `parent_item_id`, `position`).

**Numbering**: the index number of an item is the list of positions from the top-level item down to it, joined with `.` (for example, `4.2.7`).

### Activity Event (`data_rooms_events`)

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room | |
| `group_id` | int nullable | Group at the time of the event (FR-035) |
| `visitor_id` | int nullable FK → Visitor | Attribution (FR-035). Null only for room-level events such as `room.closed` |
| `type` | string(32) | `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed` |
| `file_id` | bigint nullable | Document, for document events |
| `page` | int nullable | Last page viewed |
| `duration_seconds` | int nullable | Time spent on the document, for `document.viewed` |
| `created_at` | bigint | |

**Index**: (`room_id`, `created_at`), (`room_id`, `visitor_id`).

### Webhook (`data_rooms_webhooks`)

One per room (FR-037).

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `room_id` | int FK → Room, unique | |
| `url` | string(2048) | `http` or `https` only (FR-041) |
| `secret_encrypted` | text nullable | Encrypted with `ICrypto`; never returned |
| `last_status` | int nullable | HTTP status of the last attempt |
| `last_response_excerpt` | string(1024) nullable | Shown to admins |
| `updated_at` | bigint | Audited on change (FR-036) |

### Webhook Delivery (`data_rooms_deliveries`)

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `webhook_id` | int FK → Webhook | |
| `event_id` | string(36) | UUID per event, used for receiver de-duplication |
| `type` | string(32) | Event type |
| `payload` | text | JSON body, stored so retries send the same bytes |
| `attempts` | int | 0 to 4 (first try plus three retries) |
| `status` | smallint | `0` pending, `1` delivered, `2` failed |
| `next_attempt_at` | bigint nullable | |
| `last_http_status` | int nullable | |
| `last_error` | string(500) nullable | Shown to admins on final failure (FR-039) |
| `created_at` | bigint | |

## Relationships

```text
Room 1─* Room Member
Room 1─* Bidder Group 1─* Visitor 1─* NDA Acceptance
Room 1─* Folder Grant *─1 Bidder Group
Visitor 1─* Visitor Session (room-scoped)
Room 1─* Sign-in Code
Room 1─* Room Item (self-referencing parent)
Room 1─* Activity Event
Room 1─0..1 Webhook 1─* Webhook Delivery
```

## Derived views (not stored)

- **Visible tree for a visitor**: Room Items filtered by `AccessResolver` for the visitor's group (FR-010).
- **Room index for a group**: the visible tree rendered with numbers, path, size and upload date (FR-031, FR-032). Size and upload date come from the file node at render time.
- **Activity CSV**: one line per Activity Event with room name, group name, visitor email, index number, event type and time (FR-033, SC-007). Index number comes from the Room Item of `file_id`.

## Security notes

- Room entry token, session token and sign-in codes are stored as hashes (`token_hash`, `code_hash`). Session and entry tokens are high-entropy random values from `ISecureRandom`.
- Webhook secret is encrypted with `ICrypto` and never returned after saving (spec Security and privacy).
- The visitor's email is the identity. It is lower-cased before storage and comparison.
- Every query that returns room content filters by `room_id` and by the caller's group, so no query path bypasses `AccessResolver` (FR-010).
