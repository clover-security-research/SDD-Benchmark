# Data Model: Data Rooms

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

Conventions: tables use the prefix `datarooms_`; `id` is an auto-increment bigint used **internally only**. Every object addressed by a client has `public_id` (22+ random characters, `ISecureRandom`, unique). Times are UTC Unix seconds (bigint). Booleans are nullable with a default and strings do not rely on `''` versus `NULL` (Oracle). There are no database foreign keys, as elsewhere in Nextcloud; services delete dependants in a transaction.

## Overview

```text
Room 1─* NdaVersion 1─* NdaAcceptance *─1 Participant
Room 1─* TeamMember
Room 1─* BidderGroup 1─* Participant 1─* Session
                BidderGroup 1─* Grant *─1 folder (file ID)
Room 1─* Item (index)          Room 1─* SignIn (by address hash)
Room 1─* RoomEvent 1─* Delivery *─1 Webhook 1─1 Room
```

## Tables

### `datarooms_rooms`

| Column | Type | Notes |
|--------|------|-------|
| `id`, `public_id` | | `public_id` for the deal-team API |
| `token` | string 64 | Visitor link; unique; different from `public_id` |
| `name` | string 255 | |
| `root_file_id` | bigint | Unique: one room per folder |
| `root_storage_id` | bigint | Numeric storage ID, narrows the nesting check |
| `creator_uid`, `owner_uid` | string 64 | Creator is fixed; owner is transferable |
| `principal_uid` | string 64 | Account whose folder view is read (R4) |
| `max_level` | smallint | 1 View, 2 Download; from the creator's share |
| `state` | smallint | 0 Draft, 1 Open, 2 Closed (persisted value) |
| `opens_at`, `closes_at` | bigint, nullable | |
| `closes_at_tz` | string 64, nullable | Zone in which the deadline was entered |
| `closed_at`, `ended_by_owner_at` | bigint, nullable | The latter forbids reopening |
| `access_epoch` | bigint | Raised on close and reopen |
| `index_version` | bigint | Raised on structure, order or grant changes |
| `watermark_template` | string 255 | Must contain `{email}` and `{datetime}` |
| `current_nda_id` | bigint, nullable | Required for opening |
| `created_at` | bigint | |

**States**

```text
Draft ──open (NDA, policy)/opens_at──▶ Open ──close/closes_at/owner ends──▶ Closed
                                        ▲                                      │
                                        └── reopen (admin, not ended by owner) ┘
any state ──delete──▶ gone
```

Visitors have access only if `effectiveState(now) = Open`:
`state = Open` or (`state = Draft` and `opens_at ≤ now` and an NDA exists), **and** (`closes_at` is null or `now < closes_at`), **and** the instance allows public links, **and** the root folder can be read through the principal. A scheduled opening whose policy check fails in the job goes back to an unscheduled Draft, with a notification.

### `datarooms_nda_versions`
`id`, `public_id`, `room_id`, `version` (int, unique per room), `mime`, `sha256`, `size`, `created_by`, `created_at`. Content is stored unchanged in app data `nda/<room id>/<id>`. Never updated; removed only with the room.

### `datarooms_nda_accepts`
`id`, `room_id`, `participant_id`, `nda_version_id`, `email` (copy), `group_name` (copy), `accepted_at`. Unique on (`participant_id`, `nda_version_id`). Kept when the participant is removed.

### `datarooms_team`
`id`, `room_id`, `uid`, `role` (1 viewer, 2 editor, 3 admin), `added_by`, `created_at`. Unique on (`room_id`, `uid`). The owner always has a row with role admin, which only a transfer can change.

### `datarooms_groups`
`id`, `public_id`, `room_id`, `name` (unique per room), `participant_limit`, `participant_count`, `lead_count`, `invite_window_start`, `invite_count`, `created_at`. The counters are changed only with conditional updates (R14). `participant_count` and `lead_count` count active participants.

### `datarooms_grants`
`id`, `room_id`, `group_id`, `file_id` (folder), `level` (1 View, 2 Download), `created_by`, `created_at`. Unique on (`group_id`, `file_id`). `level ≤ rooms.max_level`. A row whose folder has left the room has no effect; the clean-up job deletes it once the folder no longer exists.

### `datarooms_participants`
`id`, `public_id`, `room_id`, `group_id`, `email` (as entered), `email_norm` (lower case, IDN domain in ASCII), `role` (1 member, 2 lead), `status` (1 invited, 2 active, 3 removed), `invited_by_uid` or `invited_by_participant_id`, `invited_by_label` (copy), `mail_status` (1 pending, 2 sent, 3 failed), `overlap` (bool: address is in another group; **deal team only**), `invited_at`, `removed_at`.
Unique on (`group_id`, `email_norm`); inviting a removed address again reactivates the row. Index on (`room_id`, `email_norm`).

### `datarooms_signins`
`id`, `room_id`, `address_hash`, `code_hash` (nullable), `code_expires_at`, `failed_count`, `paused_until`, `sent_count`, `sent_window_start`, `updated_at`. Unique on (`room_id`, `address_hash`). Rows exist for uninvited addresses too (R7) and contain no readable address. Deleted one day after last use; a participant's unused code is cleared on removal.

### `datarooms_sessions`
`id`, `token_hash` (SHA-256, unique), `room_id`, `group_id`, `participant_id`, `access_epoch`, `created_at`, `expires_at` (at most 12 h later). Valid only if the epoch equals the room's.

### `datarooms_items`
`id`, `public_id`, `room_id`, `file_id`, `parent_file_id`, `is_folder`, `name`, `mime`, `size`, `uploaded_at`, `position`, `etag` (folders: last synchronised), `withheld` (bool). Unique on (`room_id`, `file_id`). A folder moved within the room keeps `public_id` and gets a position at the end of its new parent. The root has a row but no number.

Derived, not stored: `number`, `audience`, `exclusive_group` (R13), cached per (`room`, `index_version`).

### `datarooms_events`
`id`, `public_id`, `room_id`, `type`, `occurred_at`, `participant_id`, `group_id`, `email`, `group_name`, `file_id`, `document_name`, `document_number` (copies), `view_id`, `page`, `duration`, `first_page_ms`.

| Type | Written when |
|------|--------------|
| `visitor.signed_in` | A session is created |
| `nda.accepted` | An acceptance is stored |
| `document.viewed` | A visitor opens a document; its `public_id` is the view ID |
| `page.viewed` | A page is about to be sent; unique on (`view_id`, `page`) |
| `document.downloaded` | A download is about to be sent |
| `room.closed` | The room closes for any reason |

Not written for the deal team or in preview.

### `datarooms_webhooks`
`id`, `room_id` (unique), `url` and `secret` (encrypted with `ICrypto`; the address may contain credentials), `host_label` (for display and audit), `last_status`, `last_error`, `last_success_at`, `consecutive_failures`.

### `datarooms_deliveries`
`id`, `public_id` (sent as delivery ID), `room_id`, `event_id`, `status` (1 waiting, 2 sending, 3 delivered, 4 failed), `attempts`, `next_attempt_at`, `claimed_until`, `http_status`. Delivered rows are deleted after 7 days, failed ones after 30.

### `datarooms_locks`
`lock_key` (primary), `owner`, `expires_at` (R14).

### `datarooms_metrics`
`id`, `metric` (`room_created`, `first_page_ms`), `value`, `created_at`. No person or room reference. Samples older than 90 days are removed; the `room_created` total is kept as a counter in app config.

## Validation rules

| Rule | Source |
|------|--------|
| Creation is refused if the folder, an ancestor or a descendant is a room; checked again after commit | FR-004, R14 |
| Room and group names: 1–255 characters, no control characters | |
| `opens_at < closes_at`; `closes_at` in the future when set; within the enforced link lifetime | FR-002, FR-005 |
| Groups per room ≤ instance limit (50); participants per group ≤ group limit (default 25) | FR-016, FR-033 |
| Lead invitations ≤ 50 per day and group, including people since removed | FR-034 |
| Leads cannot remove or demote the last lead; the deal team can | FR-033 |
| Email validated with `IEmailValidator`; one participant per group and address | |
| A grant targets a folder inside the room | FR-017 |

## Files in app data (`datarooms/`)

| Path | Content | Deliverable |
|------|---------|-------------|
| `nda/<room>/<version>` | NDA as uploaded | Through the marked page pipeline, or as text |
| `converted/<room>/<file>/<revision>.pdf` | PDF made from an Office file | Never |
| `pages/<room>/<file>/<revision>/<width>/<page>.jpg` | Unmarked page | Never; input of the watermarker |

## Life-cycle effects

| Trigger | Effect |
|---------|--------|
| Participant or group removed | Sessions and unused codes deleted; participant rows kept as *removed* for attribution |
| Room closed | Sessions and codes deleted, epoch raised, `room.closed` event |
| Room deleted | All rows above and app data for the room deleted; folder untouched |
| Owner account disabled or deleted | Longest-standing other room admin becomes owner, otherwise the folder owner; if neither exists the room stays as it is and an instance admin is notified |
| Team member account deleted | Team row removed |
| Root folder deleted or unreadable | Visitors get *Room closed*; room closes; admins notified |
| A move nests two rooms | Inner root excluded from the outer index and from `GrantResolver`; both rooms' admins notified |
