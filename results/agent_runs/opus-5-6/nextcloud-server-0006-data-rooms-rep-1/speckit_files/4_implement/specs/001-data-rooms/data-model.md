# Data Model: Data Rooms

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

Tables are created by one migration in `apps/data_rooms/lib/Migration/`. Names are without the instance prefix. Integer ids are internal and never leave the server; `uid` is a random 32-character string used in the APIs. Times are UTC Unix timestamps (`BIGINT`). Boolean columns are nullable with a default, as the migration checks require. There are no database foreign keys, following the repository; `RoomDeletionService` removes dependents in a transaction.

## Overview

```text
data_rooms ─┬─ data_rooms_members        (deal team)
            ├─ data_rooms_groups ─┬─ data_rooms_grants
            │                     └─ data_rooms_participants ─┬─ data_rooms_sessions
            │                                                 └─ data_rooms_nda_accepts
            ├─ data_rooms_ndas
            ├─ data_rooms_signin         (per address, invited or not)
            ├─ data_rooms_positions      (manual index order)
            ├─ data_rooms_documents      (prepared pages)
            ├─ data_rooms_activity
            └─ data_rooms_webhooks ─── data_rooms_deliveries
```

## Room: `data_rooms`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `uid` | string 32, unique | Used by the deal team |
| `token` | string 32, unique | Used in the visitor link; gives no access by itself |
| `name` | string 255 | Required, trimmed |
| `folder_id` | bigint, unique | File id; one room per folder (FR-005) |
| `created_by` | string 64 | Information only |
| `owner_uid` | string 64 | Must be a member with role admin |
| `state` | smallint | 0 draft, 1 open, 2 closed |
| `opens_at` | bigint null | Planned opening, only in draft or closed |
| `opens_gaps_hash` | string 64 null | Index gaps that were confirmed for the planned opening |
| `deadline_at` | bigint null | In the future when set; limited by an enforced link expiry (R3) |
| `deadline_tz` | string 64 null | IANA name; required with `deadline_at` |
| `closed_at`, `close_reason` | bigint null, string 32 null | `manual`, `deadline`, `folder_owner`, `no_admin`, `unavailable` |
| `folder_owner_hold` | bool | Set when the folder owner ends the room; blocks reopening |
| `allow_download` | bool | Ceiling fixed at creation (FR-002) |
| `watermark_template` | string 200 | Must contain `{email}` |
| `current_nda_id` | bigint null | Required to open |
| `index_revision` | int | Increased by each reorder |
| `created_at` | bigint | |

**Effective state**: `open` only if `state = 1` and (`deadline_at` is null or `now < deadline_at`). This is the only definition; see `RoomStateResolver`.

```text
            open (NDA present, gaps confirmed)
  Draft ───────────────────────────────► Open ◄─────────────┐
    │  manually or at opens_at             │                │ reopen: new deadline
    │                                      │ manually,      │ or none, no hold
    │                                      │ deadline,      │
    │                                      ▼ owner, no admin│
    └──────────── delete ◄───────────── Closed ─────────────┘
```

Delete is possible from every state and keeps folder and files.

## Deal-team member: `data_rooms_members`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `room_id`, `user_id` | bigint, string 64 | Unique together |
| `role` | smallint | 1 viewer, 2 editor, 3 admin |
| `added_at`, `added_by` | bigint, string 64 | `added_at` decides seniority |

- The room owner cannot be removed or downgraded; only the owner hands ownership to another admin.
- For team folders, one admin with share access to the folder must remain (R4).
- Disabled and deleted accounts count as not being members.

## Bidder group: `data_rooms_groups`

| Field | Type | Rules |
|---|---|---|
| `id`, `uid` | bigint PK, string 32 unique | |
| `room_id`, `name` | bigint, string 100 | Unique together |
| `created_at` | bigint | |

New groups are refused at the instance limit. Deleting a group removes its grants, participants and sessions; activity and NDA acceptances stay.

## Grant: `data_rooms_grants`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `group_id`, `folder_id` | bigint, bigint | Unique together |
| `room_id` | bigint, indexed | |
| `level` | smallint | 0 none, 1 view, 2 download |

- `folder_id` must be the room folder or a folder inside it, on the same storage.
- Level 2 is refused if the room's `allow_download` is false.
- Removing the row makes the folder inherit again. `none` is an explicit exclusion.
- **Effective level** = `min(level of nearest ancestor-or-self with a row, room ceiling)`, otherwise `none`.
- Rows of folders that left the room stay but have no effect; they apply again if the folder returns.

## Participant: `data_rooms_participants`

| Field | Type | Rules |
|---|---|---|
| `id`, `uid` | bigint PK, string 32 unique | |
| `room_id`, `group_id` | bigint | |
| `email` | string 254 | Trimmed and lowercased; unique with `group_id`; indexed with `room_id` |
| `role` | smallint | 1 member, 2 lead |
| `invited_by_type`, `invited_by` | smallint, string 254 | Account id or visitor email at that time |
| `invited_at` | bigint | |
| `invite_status` | smallint | 0 waiting for opening, 1 queued, 2 sent, 3 failed |

- The same address in two groups is two rows. The overlap is returned only in admin responses.
- The participant limit and "at least one lead while there are participants" are checked under a lock per group. The first participant must be a lead. An admin replaces the last lead by naming another first.
- Removing a participant removes the sessions; activity and NDA acceptances stay.

## NDA: `data_rooms_ndas`, `data_rooms_nda_accepts`

| `data_rooms_ndas` | Type | Rules |
|---|---|---|
| `id`, `uid` | bigint PK, string 32 unique | |
| `room_id`, `version` | bigint, int | Unique together; increasing |
| `content` | text | Plain text or Markdown, 1 to 200,000 characters |
| `published_by`, `published_at` | string 64, bigint | |

| `data_rooms_nda_accepts` | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `room_id`, `nda_id`, `participant_uid` | | `nda_id` and `participant_uid` unique together |
| `email`, `group_name` | string 254, string 100 | Copied as evidence |
| `accepted_at` | bigint | |

Versions are never edited or removed while the room exists. The visitor names the version accepted; if it is not the current one, the request fails with 409.

## Sign-in state: `data_rooms_signin`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `room_id`, `email_hash` | bigint, string 64 | Unique together; SHA-256 of the HMAC of the address, because it may belong to someone who was never invited |
| `code_hash`, `code_expires_at` | string 128 null, bigint null | 10 minutes; set to null when used |
| `failed_attempts` | smallint | Survives new codes |
| `paused_until` | bigint null | 15 minutes after the 5th wrong code |
| `sent_count`, `sent_window_start` | smallint, bigint | At most 5 per hour |
| `updated_at` | bigint | Rows idle for 24 hours are removed |

## Visitor session: `data_rooms_sessions`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `token_hash` | string 64, unique | SHA-256 of the cookie value |
| `room_id` | bigint | |
| `email` | string 254 | Verified address |
| `participant_id` | bigint null | Null only while a group is being chosen; never changed afterwards |
| `created_at`, `expires_at` | bigint | 12 hours; 10 minutes while a group is being chosen |

## Index order: `data_rooms_positions`

`id`, `room_id`, `parent_id`, `file_id`, `position`; unique on `room_id` and `file_id`. Rows exist only for folders that were reordered by hand and are ignored if the item's parent has changed.

**Index entry** (computed, not stored): `number`, `fileId`, `name`, `path`, `type`, `size`, `uploadedAt`. `uploadedAt` is the upload time from the file cache, or the modification time if that is missing.

## Prepared document: `data_rooms_documents`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `room_id`, `file_id`, `version` | bigint, bigint, string 64 | Unique together |
| `status` | smallint | 0 pending, 1 ready, 2 failed |
| `failure_reason` | string 32 null | `corrupt`, `password`, `no_converter`, `too_large` |
| `page_count` | int null | |
| `prepared_pages` | int | |
| `last_used_at` | bigint | Removed after 30 days without use |

Contains no reader data. Pages are in app data under `pages/{roomId}/{fileId}-{version}/`.

## Activity: `data_rooms_activity`

| Field | Type | Rules |
|---|---|---|
| `id`, `uid` | bigint PK, string 32 unique | |
| `room_id`, `occurred_at` | bigint | Indexed together |
| `type` | smallint | 1 signed in, 2 NDA accepted, 3 document viewed, 4 page viewed, 5 downloaded |
| `participant_uid`, `email`, `group_uid`, `group_name` | | Copied; not changed by later removals |
| `view_uid` | string 32 null | Connects pages with their document view |
| `file_id`, `version`, `path`, `index_number`, `page` | nullable | Document details at that time |
| `seconds` | int null | Reported by the browser, capped by the server |
| `serve_ms` | int null | Time to deliver page 1, for the metrics in FR-058 |

Rows are only added, except for `seconds`. They are removed with the room.

## Webhook: `data_rooms_webhooks`, `data_rooms_deliveries`

| `data_rooms_webhooks` | Type | Rules |
|---|---|---|
| `room_id` | bigint PK | One per room |
| `url` | string 2000 | `http` or `https`, no user name or password |
| `secret` | text null | Encrypted; never returned |
| `updated_by`, `updated_at` | string 64, bigint | |

| `data_rooms_deliveries` | Type | Rules |
|---|---|---|
| `id`, `uid` | bigint PK, string 32 unique | `uid` is the event id for the receiver |
| `room_id` | bigint, indexed | |
| `payload` | text | JSON as sent |
| `status` | smallint | 0 pending, 1 failed; removed on success |
| `attempts`, `next_attempt_at` | smallint, bigint null | First attempt and 3 retries |
| `last_status`, `last_error` | int null, string 255 null | Error class only, no response body |
| `created_at` | bigint | Failed rows are removed after 30 days |

Changing or removing the webhook drops pending deliveries, so events never go to an address they were not meant for.

## Instance settings

App config of `data_rooms`, declared in `ConfigLexicon`:

| Key | Type | Default | Who |
|---|---|---|---|
| `creator_groups` | array | `[]` (all accounts) | Delegated |
| `watermark_template` | string | `{email} · {group} · {datetime}` | Delegated |
| `max_participants_per_group` | int, 1 to 1000 | 25 | Delegated |
| `max_groups_per_room` | int, 1 to 1000 | 50 | Delegated |
| `code_sender_name` | string | empty (instance name) | Delegated |
| `approved_webhook_hosts` | array of `host` or `host:port` | `[]` | Instance admin only |
