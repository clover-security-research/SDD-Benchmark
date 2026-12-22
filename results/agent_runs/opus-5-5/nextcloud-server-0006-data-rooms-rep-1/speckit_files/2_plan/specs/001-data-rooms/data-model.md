# Data Model: Data Rooms

**Feature**: `001-data-rooms` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Tables are created by one migration `apps/data_rooms/lib/Migration/Version1000Date20261212000000.php` (`SimpleMigrationStep`). Each has an `OCP\AppFramework\Db\Entity` + `QBMapper` in `apps/data_rooms/lib/Db/`. Table names are short (≤ 27 characters including the `oc_` prefix, for Oracle). All timestamps are UTC Unix seconds (`BIGINT`). "Token" columns are random strings from `ISecureRandom` (`CHAR_ALPHANUMERIC`, length 32) and are the only identifiers of groups, participants and rooms exposed to visitors (FR-011).

## Entity overview

```text
dr_rooms 1─┬─* dr_members          (deal team: internal accounts)
           ├─* dr_groups 1─┬─* dr_grants          (folder file id → VIEW|DOWNLOAD)
           │               └─* dr_participants 1─┬─0..1 dr_codes
           │                                     └─* dr_sessions
           ├─* dr_signin_fails     (keyed by HMAC(room, email); invited or not)
           ├─* dr_index_order      (explicit sibling positions)
           ├─* dr_events           (activity)
           └─* dr_deliveries       (webhook outbox)
```

Deleting a room deletes all rows in every child table (service-level cascade in one transaction, FR-006). Files are never touched.

---

## dr_rooms — Data room

| Column | Type | Notes |
|---|---|---|
| id | bigint PK autoinc | internal only |
| token | string(32) unique | public room address `/apps/data_rooms/r/{token}` |
| folder_id | bigint unique | file id of the room folder (FR-003: one room per folder) |
| owner_uid | string(64) | current owner; folder is resolved through this user's view (research R2) |
| created_by | string(64) | creator, for audit |
| name | string(255) | required, 1–255 chars |
| state | smallint | 0 = DRAFT, 1 = OPEN, 2 = CLOSED |
| opens_at | bigint null | optional |
| deadline_at | bigint null | bid deadline |
| timezone | string(64) | owner's IANA zone at last save (FR-039) |
| nda_text | text | Markdown/plain text; required before opening |
| nda_version | int | starts at 1; +1 on each NDA publish |
| watermark_template | text | defaults from admin setting; placeholders `{email}` `{group}` `{datetime}` `{room}` |
| webhook_url | string(2048) null | http/https only |
| webhook_secret | text null | `ICrypto`-encrypted; never returned (FR-038) |
| created_at, updated_at | bigint | |

**Validation**
- Folder must be a folder the actor can open with `PERMISSION_SHARE` (FR-001/002), must not already be a room, must not be an ancestor or descendant of another room's folder (FR-003). Ancestor/descendant check: compare the candidate's path in the creator's view with every existing room folder resolved in the *same* view, plus a check via `IRootFolder` on the owner-independent storage path (`getInternalPath` + storage id) to catch rooms created by other users on the same underlying folder tree.
- `deadline_at` must be in the future at save time and `> opens_at` when both are set (edge case).
- `nda_text` non-empty and `name` non-empty to transition DRAFT → OPEN.

**State transitions**

```text
DRAFT ──open (manual or opens_at ≤ now)──▶ OPEN ──close (manual or deadline_at ≤ now)──▶ CLOSED
                                            ▲                                            │
                                            └──────────── reopen (room admin) ───────────┘
```
- Reopening a room whose deadline has passed requires a new future deadline or clearing it.
- *Effective* state for access checks: `OPEN` and (`deadline_at` is null or `> now`) and folder resolvable with READ+SHARE; otherwise CLOSED or UNAVAILABLE (research R2, R10).

## dr_members — Deal-team membership

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint FK | |
| user_id | string(64) | internal account |
| role | smallint | 1 = VIEWER, 2 = EDITOR, 3 = ADMIN |
| added_by | string(64) | |
| created_at | bigint | |

Unique (room_id, user_id). The owner always has an ADMIN row; `dr_rooms.owner_uid` designates which admin is owner. Hand-over (FR-005): target must be an ADMIN and must have the folder with `PERMISSION_SHARE` in their own view; `owner_uid` and `folder_id` resolution switch to the new owner; previous owner stays ADMIN. The owner cannot be removed or demoted without a hand-over first.

## dr_groups — Bidder group

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | internal only |
| token | string(32) unique | exposed to the group's own visitors and to the deal team |
| room_id | bigint FK | |
| name | string(255) | unique per room |
| participant_limit | int | default from admin setting (25) at creation; admin-editable |
| created_at | bigint | |

Validation: count per room < `max_groups_per_room` (50) on create (US2-6).

## dr_grants — Folder grant

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| group_id | bigint FK | |
| file_id | bigint | folder inside the room folder (or the room folder itself) |
| level | smallint | 1 = VIEW, 2 = DOWNLOAD |

Unique (group_id, file_id). Validation at save: `file_id` resolves to a folder inside the room folder. At request time, resolution is "nearest granted ancestor wins" (research R5); grants whose folder no longer resolves inside the room are ignored and shown as *orphaned* to admins.

## dr_participants — Visitor

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | internal only |
| token | string(32) unique | |
| room_id | bigint FK | denormalised for the FR-023 constraint |
| group_id | bigint FK | |
| email | string(254) | normalised: trimmed, lower-cased; validated with `IEmailValidator` |
| role | smallint | 1 = MEMBER, 2 = LEAD |
| invited_by_type | string(16) | `member` (deal team) or `participant` (lead) |
| invited_by | string(64) | user id or participant token |
| nda_version | int null | last accepted version |
| nda_accepted_at | bigint null | |
| created_at | bigint | |

Unique (room_id, email) — FR-023. Group's participant count < `participant_limit` on invite (FR-022). A lead cannot demote/remove themselves if they are the group's last lead; room admins can.

## dr_codes — Sign-in code

| Column | Type | Notes |
|---|---|---|
| participant_id | bigint PK/FK | at most one active code per participant |
| code_hash | string(64) | `HMAC-SHA256(code, secret‖roomId‖participantId)` (research R4) |
| expires_at | bigint | issued + 600 |
| sent_count_hour | int | for per-address hourly limit (10) |
| hour_window_start | bigint | |
| last_sent_at | bigint | for 60 s spacing |

Consumed (row's `code_hash` cleared) on successful verification. Expired rows purged by `CleanupJob`.

## dr_signin_fails — Failed code attempts

| Column | Type | Notes |
|---|---|---|
| key_hash | string(64) PK | `HMAC-SHA256(lower(email), secret‖roomId)` — computed for any submitted address |
| room_id | bigint | for cascade |
| failures | int | reset on success or after lock expiry |
| locked_until | bigint null | now + 900 after the 5th failure |
| updated_at | bigint | |

## dr_sessions — Visitor session

| Column | Type | Notes |
|---|---|---|
| id | string(64) PK | random; stored in `ISession` |
| participant_id | bigint FK | |
| created_at | bigint | expires at `created_at + 43200` (12 h, FR-017) |
| last_seen_at | bigint | |

Deleted when participant, group or room is deleted; all sessions of a room are not deleted on close (closure is enforced via effective state) so that reopening restores access after a new sign-in only if not expired.

## dr_index_order — Explicit ordering

| Column | Type | Notes |
|---|---|---|
| room_id | bigint | |
| parent_id | bigint | folder file id |
| file_id | bigint | child file id |
| position | int | 0-based |

PK (room_id, file_id). Index number of a node = dotted list of 1-based positions of each ancestor below the room folder, where positions are computed over **all** current children of the parent: explicitly ordered children first by `position`, then the rest alphabetically (natural, case-insensitive). Stale rows (child moved/deleted) are ignored and pruned on reorder.

**Index entry (computed, not stored)**: `{ number: "4.2.7", fileId, path (relative to room), type: folder|file, size, uploadedAt (mtime) }`.

## dr_events — Activity

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | |
| group_id | bigint null | |
| participant_id | bigint null | |
| email | string(254) | denormalised so history survives participant deletion (edge case: deleted group) |
| group_name | string(255) | denormalised |
| type | string(32) | `visitor.signed_in`, `nda.accepted`, `document.viewed`, `page.viewed`, `document.downloaded`, `room.closed` |
| file_id | bigint null | |
| index_number | string(64) null | at time of event |
| file_path | string(4000) null | at time of event |
| page | int null | for `page.viewed` |
| duration_ms | bigint null | accumulated via heartbeat for views |
| view_id | string(32) null | groups a `document.viewed` with its pages/heartbeats |
| nda_version | int null | for `nda.accepted` |
| created_at | bigint | |

Indexes: (room_id, created_at), (room_id, group_id), (room_id, participant_id). Preview-as-group (FR-012) never writes events. Never exposed to visitors (FR-034).

## dr_deliveries — Webhook outbox

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | |
| event_type | string(32) | |
| payload | text | JSON per [contracts/webhook-events.md](./contracts/webhook-events.md) |
| attempts | smallint | 0..4 |
| next_attempt_at | bigint | |
| last_status | int null | HTTP status or 0 for network error |
| created_at | bigint | |

Rows are deleted after success or after the 4th failed attempt (initial + 3 retries over 30 min, FR-035); final failure is logged at warning level without URL secrets or payload.

## Configuration (IAppConfig, app `data_rooms`)

| Key | Type | Default | FR |
|---|---|---|---|
| `allowed_groups` | array (JSON) | `[]` = all accounts | FR-001, FR-040 |
| `watermark_template` | string | `{email} · {group} · {datetime}` | FR-025 |
| `participants_per_group` | int | 25 | FR-022 |
| `max_groups_per_room` | int | 50 | FR-008 |
| `mail_sender_name` | string | instance name from theming | FR-040 |
| `webhooks_allow_internal` | bool | false | FR-036 |

## Non-persistent caches

- `IAppData` folder `pages/<fileId>/<etag>/`: `source.pdf` (Office conversion result), `<n>.webp` (un-watermarked page rasters), `meta.json` (page count). Never served directly (FR-026); stale etags removed by listener + `CleanupJob` (FR-029).
