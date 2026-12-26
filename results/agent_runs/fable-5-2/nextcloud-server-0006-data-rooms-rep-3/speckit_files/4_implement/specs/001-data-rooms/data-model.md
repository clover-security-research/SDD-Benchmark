# Data Model: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables are created by one migration in `apps/datarooms/lib/Migration`. Names are given without the instance's table prefix and stay within the length limits of all supported databases. Primary keys are Snowflake IDs stored as strings (`SnowflakeAwareEntity`) unless noted. Times are UTC.

## Overview

```text
Room 1 ──── * TeamMember            (accounts: admin | editor | viewer)
Room 1 ──── * BidderGroup 1 ──── * Participant 1 ──── 0..1 SignInCode
                  │ 1
                  └──── * Grant      (folder file ID → view | download)
Room 1 ──── * OrderEntry             (parent file ID, file ID, position)
Room 1 ──── * Event                  (activity; copies of email and group name)
RenderState                          (per file version; visitor-independent, not per room)
```

Visitor sessions are not a table: they are an entry in the Nextcloud session, validated against Room and Participant on every request (research R4).

## Room — `datarooms_rooms`

| Field | Type | Notes |
|---|---|---|
| id | snowflake | |
| token | string(32), unique | Random link token (`ISecureRandom`); the only room reference visitors hold |
| root_file_id | bigint, unique | The folder. Unique ⇒ one room per folder (FR-003) |
| name | string(255) | |
| state | smallint | `draft`, `open`, `closed` |
| opens_at | datetime, nullable | |
| deadline | datetime | Bid deadline |
| timezone | string(64) | Owner's time zone, for display |
| owner_uid | string(64) | Always also a TeamMember with role admin |
| access_uid | string(64) | Anchoring admin whose share right carries the room (research R2) |
| nda_text | text | |
| nda_version | int | Starts at 1; +1 on every replacement |
| watermark_template | string(255) | Must contain `{email}` |
| participant_limit | int | Copied from the instance default at creation |
| session_epoch | int | +1 on every close; invalidates visitor sessions |
| order_version | int | +1 on every reorder; part of the index cache key |
| webhook_url | string(2000), nullable | |
| webhook_secret | text, nullable | Encrypted (`ICrypto`); never returned |
| created_at | datetime | |

**Validation**

- Creation: actor may create rooms (admin setting), folder is not the user's root, actor passes the resolver check (share right + sharing policy), no room at, above or below the folder.
- `deadline` must be in the future when the state changes to `open`.
- `watermark_template`: contains `{email}`; placeholders limited to `{email}`, `{group}`, `{datetime}`, `{room}`.
- `webhook_url`: accepted only by `WebhookDestinationPolicy`.

**State transitions**

```text
            open (admin) / opens_at reached
   draft ───────────────────────────────────► open
     ▲                                          │ close (admin) / deadline reached
     │ no admin can share the folder any more   ▼
     └──────────────── open ◄──────────────── closed
                             reopen (admin, deadline in the future)
```

- `open → closed`: `session_epoch` +1, event `room.closed`, audit entry.
- `open → draft` (access lost, or folder deleted): `session_epoch` +1, audit entry.
- Effective state: an `open` room whose deadline has passed is treated as `closed` on every request before the job persists it.
- Delete: removes the room and every dependent row and cached render; the folder is untouched.

## TeamMember — `datarooms_team`

| Field | Type | Notes |
|---|---|---|
| id | snowflake | |
| room_id | snowflake | |
| uid | string(64) | Account of the instance |
| role | smallint | `admin`, `editor`, `viewer` |
| added_by | string(64) | |

Unique `(room_id, uid)`.

**Rules**: the owner is always `admin` and cannot be removed or downgraded; ownership can be handed only to another `admin`, the former owner stays `admin`. When the owner's account is deleted, ownership passes to another admin; if `access_uid` is removed, the resolver re-anchors.

## BidderGroup — `datarooms_groups`

| Field | Type | Notes |
|---|---|---|
| id | snowflake | Never sent to visitors |
| room_id | snowflake | |
| name | string(255) | Shown to the deal team and the group's own participants only |
| created_by | string(64) | |

Unique `(room_id, name)`. Count per room ≤ instance maximum (default 50), checked on create. Deleting a group deletes its grants, participants and codes.

## Grant — `datarooms_grants`

| Field | Type | Notes |
|---|---|---|
| id | snowflake | |
| room_id | snowflake | Denormalised for cleanup and the room-scoped query |
| group_id | snowflake | |
| folder_file_id | bigint | Must resolve to a folder inside the room folder |
| level | smallint | `view`, `download` |

Unique `(group_id, folder_file_id)`.

**Evaluation**: for a node, the nearest folder on the path from its parent up to the room root that has a grant for the group decides the level; none ⇒ the node does not exist for the group.

## Participant — `datarooms_participants`

| Field | Type | Notes |
|---|---|---|
| id | snowflake | Internal |
| public_id | string(32), unique | Random; the reference used in *My team* |
| room_id | snowflake | |
| group_id | snowflake | |
| email | string(255) | Normalised (trimmed, lower case) |
| role | smallint | `lead`, `member` |
| invited_by_type | smallint | `account` or `participant` |
| invited_by | string(255) | Account uid, or the inviting lead's email |
| invited_at | datetime | |
| nda_version_accepted | int, nullable | Compared with `Room.nda_version` by the guard |
| nda_accepted_at | datetime, nullable | |

Unique `(room_id, email)` ⇒ one group per address per room (FR-023).

**Rules**

- The first participant of a group gets role `lead` (FR-024).
- Count per group ≤ `Room.participant_limit` for every inviter (FR-028).
- A lead may set only `lead` or `member`, only within their own group (FR-027).
- A group's last lead cannot demote or remove themselves; a room admin can (FR-029).
- Removal deletes the row and its code; events keep their copies of email and group name.

## SignInCode — `datarooms_codes`

| Field | Type | Notes |
|---|---|---|
| participant_id | snowflake, primary key | One row per participant ⇒ a new code replaces the old one; the participant fixes the room |
| code_hash | string(64), nullable | HMAC of the code; null after use |
| expires_at | datetime, nullable | Issue time + 10 minutes |
| failed_attempts | int | Reset on successful sign-in or when a pause ends |
| paused_until | datetime, nullable | Set to now + 15 minutes at the 5th failure |

## OrderEntry — `datarooms_order`

| Field | Type | Notes |
|---|---|---|
| id | snowflake | |
| room_id | snowflake | |
| parent_file_id | bigint | |
| file_id | bigint | |
| position | int | |

Unique `(room_id, file_id)`. Children without an entry sort after positioned ones, by natural name order. Index numbers are computed, not stored (research R9). Entries for deleted or moved-out nodes are removed by the node listeners.

**Index entry (computed)**: number, path, name, type, size, upload time, file ID.

## Event — `datarooms_events`

| Field | Type | Notes |
|---|---|---|
| id | snowflake | Creation time comes from the ID |
| room_id | snowflake | |
| type | smallint | `signed_in`, `sign_in_failed`, `nda_accepted`, `document_viewed`, `document_downloaded`, `room_closed` |
| participant_id | snowflake, nullable | Null for `room_closed` |
| email | string(255), nullable | Copy |
| group_id | snowflake, nullable | |
| group_name | string(255), nullable | Copy |
| file_id | bigint, nullable | |
| index_number | string(64), nullable | As shown at the time |
| document_name | string(255), nullable | Copy |
| page | int, nullable | For views |
| duration | int, nullable | Seconds, for views; server-bounded |
| view_key | string(64), nullable | Ties a page view to one sign-in so heartbeats update the right row |
| nda_version | int, nullable | For `nda_accepted` |
| occurred_at | datetime | |

Indexes: `(room_id, occurred_at)`, `(room_id, group_id)`, `(room_id, participant_id)`, `(view_key, file_id, page)`. Kept for the life of the room and deleted with it.

## RenderState — `datarooms_renders`

| Field | Type | Notes |
|---|---|---|
| id | snowflake | |
| file_id | bigint | |
| version_key | string(64) | Derived from etag and mtime |
| status | smallint | `pending`, `ready`, `unsupported`, `failed` |
| page_count | int, nullable | |
| updated_at | datetime | |

Unique `(file_id, version_key)`. The corresponding files (converted PDF, base page images) are in app data under the same key. Contains no visitor data.

## Admin settings — `IAppConfig` (app `datarooms`)

| Key | Type | Default |
|---|---|---|
| `creator_groups` | list of group IDs | empty = all accounts |
| `default_watermark_template` | string | `{email} · {group} · {datetime}` |
| `default_participant_limit` | int | 25 |
| `max_groups_per_room` | int | 50 |
| `code_sender_name` | string | instance name |
| `webhook_internal_destinations` | list of `host` or `host:port` | empty |

## Session entry (not persisted in the database)

Key per room in `ISession`: `{ participantId, signedInAt, epoch }`. Valid when the participant and its group exist in that room, `epoch` equals `Room.session_epoch`, the effective state is `open`, and `signedInAt` is less than 12 hours ago.
