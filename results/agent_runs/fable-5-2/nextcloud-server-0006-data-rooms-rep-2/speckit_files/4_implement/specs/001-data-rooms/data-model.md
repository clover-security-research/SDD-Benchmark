# Phase 1 Data Model: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the app `data_rooms` and are created by one migration in `apps/data_rooms/lib/Migration`. Table names are given without the instance's table prefix and stay within the platform's length limits. Each table has a numeric primary key `id` that never leaves the server. Times are stored as UTC timestamps. Entities are app framework `Entity` classes with `QBMapper` mappers in `apps/data_rooms/lib/Db`.

## Overview

```text
Room 1 ── * TeamMember
Room 1 ── * NdaVersion
Room 1 ── * BidderGroup 1 ── * Participant
BidderGroup 1 ── * Grant (folder file id, level)
Room 1 ── * IndexEntry (file id, parent, position)
Room 1 ── * SignInCode (per address)      Room 1 ── * SignInThrottle (per address hash)
Participant 1 ── * VisitorSession
Room 1 ── * Event (participant, group, document)
```

## Room (`dr_rooms`)

| Field | Type | Notes |
|---|---|---|
| `token` | string(32), unique | Random public identifier; the room's address |
| `folder_id` | bigint, unique | File id of the room folder (FR-003: one room per folder) |
| `storage_id` | bigint | Numeric storage id of the folder, for the nesting check and to exclude other mounts |
| `owner_uid` | string(64) | Always also an admin row in `dr_team` |
| `name` | string(255) | |
| `state` | smallint | 0 draft, 1 open, 2 closed |
| `suspended` | boolean | Set when no admin holds the right to share (FR-009) |
| `open_at` | datetime, null | Optional opening date |
| `deadline` | datetime, null | Optional bid deadline |
| `timezone` | string(64) | Owner's time zone when the dates were set; shown with both dates |
| `nda_version` | int | 0 while no NDA text exists; points to `dr_nda` |
| `watermark_template` | string(500) | Defaults to the instance template |
| `webhook_url` | string(2000), null | |
| `webhook_secret` | text, null | Encrypted; never returned |
| `webhook_last_status` | int, null | HTTP status or 0 for no answer |
| `webhook_last_error` | string(255), null | Short reason, e.g. "destination not allowed" |
| `webhook_last_at` | datetime, null | |
| `created_at` | datetime | |

Rules:

- Name required, 1 to 255 characters.
- `state` → open only if `nda_version > 0` (FR-005) and not suspended.
- `deadline`, when set or kept on reopening, must be in the future; `open_at` must be before `deadline`.
- `watermark_template` must contain `{email}`; only `{email}`, `{group}`, `{datetime}`, `{room}` are placeholders (FR-046).
- `webhook_url` is accepted only after `WebhookDestinationGuard` passes (FR-065, FR-066).
- Effective state at request time: open means `state = 1` and (`open_at` null or reached) and (`deadline` null or not reached) and not suspended. A draft with `open_at` reached and an NDA counts as open even before the periodic job has updated `state` (FR-006).

State transitions:

```text
            open (manual, or open_at reached; needs NDA)
   Draft ───────────────────────────────────────────────▶ Open
                                                           │  close (manual, or deadline reached)
                                                           ▼
   Open ◀──────────────────────────────────────────────  Closed
            reopen (admin; deadline in the future or none)

   any state ── delete ──▶ gone (all rows of the room removed; folder untouched)
   suspended is a flag beside the state: set by failed succession, cleared when an admin with the right takes over
```

## Deal-team member (`dr_team`)

| Field | Type | Notes |
|---|---|---|
| `room_id` | bigint | |
| `uid` | string(64) | Internal account |
| `role` | smallint | 1 viewer, 2 editor, 3 admin |
| `added_at` | datetime | Determines "longest-serving" for succession |
| `added_by` | string(64) | |

Unique `(room_id, uid)`. The owner's row is always admin and cannot be removed or demoted except through handover or succession (FR-008). Rows of deleted accounts are removed by a listener.

## NDA version (`dr_nda`)

| Field | Type | Notes |
|---|---|---|
| `room_id` | bigint | |
| `version` | int | Counts up from 1 per room |
| `text` | text | Plain text shown on screen |
| `created_at`, `created_by` | datetime, string(64) | |

Unique `(room_id, version)`. Old versions are kept so that an acceptance can be matched to the text that was accepted.

## Bidder group (`dr_groups`)

| Field | Type | Notes |
|---|---|---|
| `public_id` | string(20), unique | Random; the only identifier used in APIs |
| `room_id` | bigint | |
| `name` | string(255) | Visible to the deal team and the group's own participants only (FR-014) |
| `created_at` | datetime | |

Rules: at most the instance maximum of groups per room, checked when adding (FR-013). Deleting a group deletes its grants, participants and their sessions and codes.

## Grant (`dr_grants`)

| Field | Type | Notes |
|---|---|---|
| `room_id` | bigint | |
| `group_id` | bigint | Must belong to `room_id` (FR-017) |
| `folder_id` | bigint | File id of a folder inside the room, or the room folder itself |
| `level` | smallint | 1 view, 2 download |

Unique `(group_id, folder_id)`. Effective level of a node: the grant of the nearest folder on the way from the node up to the room folder; none means the node does not exist for the group (FR-016, FR-018). Rows of deleted folders are removed.

## Participant (`dr_participants`)

| Field | Type | Notes |
|---|---|---|
| `public_id` | string(20), unique | Random |
| `room_id` | bigint | Redundant to the group, for lookups by room and address |
| `group_id` | bigint | |
| `email` | string(255) | Stored lower-cased and validated with the platform's email validator |
| `role` | smallint | 1 member, 2 lead |
| `invited_by_uid` | string(64), null | Set when a deal-team member invited |
| `invited_by_participant` | bigint, null | Set when a lead invited |
| `invited_by_label` | string(255) | Display name or address of the inviter at the time, kept after the inviter is removed |
| `invited_at` | datetime | |
| `nda_version` | int | 0 until accepted; compared with the room's current version on every request (FR-027, FR-028) |
| `nda_accepted_at` | datetime, null | |

Unique `(group_id, email)`; index `(room_id, email)`. Rules:

- The same address in the same group is refused as duplicate; the same address in another group of the room is allowed (FR-031) and tells the inviter nothing.
- At most the configured number of participants per group, checked when adding (FR-039).
- A lead cannot demote or remove the last lead of the group; a room admin can (FR-036). The check and the change run in one transaction with a lock on the group row (edge case: lead and admin act at once).
- Removal deletes the participant's sessions.

## Sign-in code (`dr_codes`)

| Field | Type | Notes |
|---|---|---|
| `room_id` | bigint | |
| `email` | string(255) | Only invited addresses get a row |
| `code_hash` | string(255) | Hash from the platform hasher; the code itself is never stored or logged |
| `expires_at` | datetime | Creation plus 10 minutes |
| `used_at` | datetime, null | |

Unique `(room_id, email)`: a new request overwrites the row, which invalidates the earlier code (FR-022).

## Sign-in throttle (`dr_throttle`)

| Field | Type | Notes |
|---|---|---|
| `room_id` | bigint | |
| `email_hash` | string(64) | SHA-256 of the lower-cased address; rows exist for any address, invited or not |
| `failed_count` | int | Wrong codes in the current window |
| `locked_until` | datetime, null | Set to now plus 15 minutes at the fifth wrong code (FR-023) |
| `requests_window_start`, `requests_count` | datetime, int | Per-address limit on code requests (FR-024) |
| `updated_at` | datetime | For cleanup |

Unique `(room_id, email_hash)`. Not touched by a new code request except for the request counters.

## Visitor session (`dr_sessions`)

| Field | Type | Notes |
|---|---|---|
| `token_hash` | string(64), unique | SHA-256 of the random token kept in the server-side session |
| `room_id` | bigint | A session is valid for this room only (FR-029) |
| `email` | string(255) | Address the code was verified for |
| `participant_id` | bigint, null | Null until a visitor with several participations has chosen one (FR-031) |
| `created_at` | datetime | Session ends 12 hours after this |

## Index entry (`dr_index`)

| Field | Type | Notes |
|---|---|---|
| `room_id` | bigint | |
| `parent_id` | bigint | File id of the containing folder (the room folder for top-level items) |
| `file_id` | bigint | Folder or document |
| `position` | int | Order within the parent |

Unique `(room_id, file_id)`; index `(room_id, parent_id, position)`. Index number of an item: the ranks, starting at 1, of each element of its path among all entries of its parent, joined with dots. Never computed from a filtered list (FR-052).

## Activity event (`dr_events`)

| Field | Type | Notes |
|---|---|---|
| `room_id` | bigint | |
| `type` | smallint | sign-in, NDA accepted, page viewed, document downloaded, room closed |
| `participant_id`, `group_id` | bigint, null | Null for room closed |
| `email`, `group_name` | string(255), null | Snapshots, so the record stays readable after removal |
| `file_id` | bigint, null | |
| `index_number`, `path` | string, null | Snapshots at the time of the event; path relative to the room folder |
| `page` | int, null | For page views |
| `duration` | int | Seconds, accumulated from heartbeats, bounded by the server (FR-058) |
| `nda_version` | int, null | For NDA acceptances |
| `session_id` | bigint, null | Lets a heartbeat be matched to the session that produced the view |
| `created_at` | datetime | |

Indexes `(room_id, created_at)`, `(room_id, group_id)`, `(room_id, participant_id)`. "Documents viewed with time spent" is the sum over page views of one document. Rows live as long as the room (FR-012).

## Instance settings (app config, no table)

| Key | Default | Notes |
|---|---|---|
| `creator_groups` | empty (all accounts) | Group ids allowed to create rooms |
| `default_watermark_template` | `{email} · {group} · {datetime}` | Must contain `{email}` |
| `max_participants_per_group` | 25 | |
| `max_groups_per_room` | 50 | |
| `mail_sender_name` | instance name | |
| `webhook_internal_allowlist` | empty | List of `host` or `host:port`, compared exactly |

## Stored outside the database

- **Base renderings**: app data folder of the app, `renders/<file id>/<version key>/` with the converted PDF where applicable, one image per page and a small metadata file (page count). No identity, no watermark, not served by any route (FR-044). Removed when the file changes, when the room is deleted and by the daily cleanup.

## Deleting a room

One transaction removes the rows of the room in `dr_events`, `dr_sessions`, `dr_codes`, `dr_throttle`, `dr_participants`, `dr_grants`, `dr_groups`, `dr_index`, `dr_nda`, `dr_team` and `dr_rooms`; renderings of documents that are in no other room are removed afterwards. The folder and its files are not touched (FR-012).
