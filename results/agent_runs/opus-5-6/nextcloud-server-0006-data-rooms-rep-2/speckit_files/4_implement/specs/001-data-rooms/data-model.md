# Data Model: Data Rooms

**Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

One migration, `Version1000Date20261225000000`, creates all tables. Entities extend `OCP\AppFramework\Db\Entity`, mappers extend `QBMapper`.

Conventions: names are shown without the `oc_` prefix. `id` is an auto-increment `BIGINT` and is never sent to visitors. Times are UTC Unix timestamps (`BIGINT`). Booleans are nullable with a default, as the supported databases require. There are no foreign keys; `RoomDeletionService` and `GroupService` delete dependent rows in a transaction.

## Overview

```text
rooms ─┬─ members                (deal team)
       ├─ nda_versions ─── nda_accept
       ├─ groups ─┬─ participants ─── sessions
       │          ├─ grants
       │          └─ invitations
       ├─ folders                (numbering decision)
       ├─ positions              (index order)
       ├─ exclusions             (hidden from the creator)
       ├─ signins                (codes, attempts, pauses)
       ├─ events
       ├─ documents              (rendering state)
       └─ webhooks ─── deliveries
leases, metrics                  (work limits, anonymous figures)
```

## Tables

### `dataroom_rooms`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| token | string(32) | random, used in the room address |
| id_secret | text | `ICrypto`-encrypted key for visitor-facing ids (R8) |
| name | string(1020) | 1–255 characters after trimming; Oracle counts bytes, so names of rooms and groups and their copies have room for four bytes per character |
| root_file_id | bigint | FR-006 |
| root_storage_id | bigint | detects foreign mounts |
| creator_uid | string(64) | first choice as principal; never changes |
| owner_uid | string(64), null | current room owner |
| folder_owner_uid | string(64), null | null for team folders |
| downloads_allowed | boolean | entitlement at creation (FR-002) |
| state | string(8) | `draft`, `open`, `closed` |
| opens_at | bigint, null | |
| deadline | bigint, null | access ends when `now >= deadline` |
| deadline_tz | string(64), null | time zone for display |
| watermark | text, null | null = instance default; must contain `{email}` |
| nda_version_id | bigint, null | version in force |
| revision | bigint | +1 on change of grants, groups, order or numbering |
| epoch | int | +1 on close and reopen; voids sessions |
| metrics_id | string(32) | link to `dataroom_metrics` |
| created_at | bigint | |

Indexes: `token` unique, `root_file_id` unique, `owner_uid`, `folder_owner_uid`, `(state, deadline)`.

### `dataroom_members`

`id`, `room_id`, `uid` (64), `role` (`admin`, `editor`, `viewer`), `created_at`. Unique `(room_id, uid)`; index `uid`.

Rules: the owner always has role `admin`. At least one admin remains. `created_at`, then `id`, decides who is longest-standing.

### `dataroom_groups`

`id`, `room_id`, `public_id` (32, random, unique), `name` (1020), `max_participants` (int, null), `revision` (int), `created_at`. Index `room_id`.

Rules: name unique within the room, ignoring case. Number of groups ≤ `max_groups` when adding. The effective participant limit is the lower of the group and instance limits.

### `dataroom_participants`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| public_id | string(32) | unique, random |
| room_id, group_id | bigint | |
| email | string(255) | normalised |
| email_hash | string(64) | HMAC with the instance secret |
| role | string(8) | `lead`, `member` |
| invited_by_uid | string(64), null | set if invited by the deal team |
| invited_by_participant | bigint, null | set if invited by a lead |
| invited_by_label | string(1020) | inviter as text, survives their removal |
| state | string(8) | `invited`, `joined` |
| created_at, joined_at | bigint | `joined_at` null until the first sign-in |

Indexes: unique `(group_id, email_hash)`; `(room_id, email_hash)`.

Rules: normalising means trim, lower case and IDN domain to ASCII, then `IEmailValidator`. The same address may occur in several groups (FR-036). A lead sees `invited_by_label` only if the inviter belongs to the lead's own group, otherwise "the deal team". Once a group has a lead, its last lead cannot leave or step down; room admins may remove anyone.

### `dataroom_grants`

`id`, `room_id`, `group_id`, `file_id`, `access` (`none`, `view`, `download`). Unique `(group_id, file_id)`; index `(room_id, file_id)`.

Rules: `file_id` is a folder in the room (the root is allowed). `download` is refused if downloads are not allowed for the room. No row means "inherit"; at the root, inherit means no access.

### `dataroom_folders`

`id`, `room_id`, `file_id`, `numbering` (`bidder_specific`, `gaps_accepted`). Unique `(room_id, file_id)`. No row means undecided.

### `dataroom_positions`

`id`, `room_id`, `parent_id`, `file_id`, `position` (int). Unique `(room_id, file_id)`; index `(room_id, parent_id)`. A row whose `parent_id` is no longer the item's parent is ignored, so a moved item is ordered like a new one in its new folder.

### `dataroom_exclusions`

`id`, `room_id`, `file_id`. Unique `(room_id, file_id)`. Top-most items the creator could not open; applies to their whole subtree (R3). Rewritten only while the creator is the principal.

### `dataroom_nda_versions`

`id`, `room_id`, `number` (int, from 1), `kind` (`text`, `pdf`), `body` (text, null), `file_name` (app data, null), `sha256` (64), `published_by`, `published_at`. Unique `(room_id, number)`. Immutable after publishing. PDF size ≤ 10 MB.

### `dataroom_nda_accept`

`id`, `room_id`, `nda_version_id`, `participant_id`, `email` (255), `group_name` (1020), `accepted_at`. Unique `(nda_version_id, participant_id)`. Email and group name are copies, so evidence survives removal of the participant. A person invited again is a new participant and must accept again.

### `dataroom_signins`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | |
| email_hash | string(64) | row exists for uninvited addresses too |
| code_hash | string(255), null | `IHasher` |
| browser_hash | string(64), null | SHA-256 of the cookie nonce |
| expires_at | bigint, null | 10 minutes after the request |
| failed | int | 0–5 |
| failed_at | bigint, null | last wrong attempt |
| paused_until | bigint, null | |
| mails | int | requests counted against the email limit, for every address |
| mails_since, last_mail_at | bigint, null | window start and last request |

Unique `(room_id, email_hash)`. Rows without activity for 24 hours are deleted. No clear-text address is stored.

### `dataroom_sessions`

`id`, `token_hash` (64, unique), `room_id`, `email_hash` (64), `participant_id` (null until a group is chosen), `epoch`, `created_at`, `expires_at` (`created_at` + 12 h, never extended). Indexes: `participant_id`, `(room_id, email_hash)`, `expires_at`.

### `dataroom_invitations`

`id`, `room_id`, `group_id`, `participant_id`, `email_hash`, `created_at`, `sent_at` (null = waiting), `attempts`. Indexes: `(group_id, created_at)`, `sent_at`.

Also the counter for FR-037, so rows stay for 24 hours after the participant is removed. Limits per group in 24 hours: 50 invitations in total, 3 to the same address. The limits apply to leads; the deal team is limited per account by `#[UserRateLimit]`.

### `dataroom_events`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| event_id | string(36) | unique UUID; same id in the webhook |
| room_id | bigint | |
| type | string(32) | see below |
| group_id, participant_id, session_id | bigint, null | |
| group_name, email | string(1020) and string(255), null | copies at the time of the event |
| file_id | bigint, null | |
| file_path | string(4000), null | cut to 4000 bytes |
| index_number | string(255), null | as seen by that group |
| file_version | string(64), null | |
| page | int, null | |
| duration | int, null | seconds, limited to plausible values |
| actor_uid | string(64), null | for `room_opened` and `room_closed` by a person |
| created_at | bigint | |

Types: `signed_in`, `signed_out`, `nda_accepted`, `document_viewed`, `page_viewed`, `document_downloaded`, `index_downloaded`, `signin_paused`, `address_in_two_groups`, `room_opened`, `room_closed`.

`signin_paused` stores the address only if it is invited; otherwise only that a pause occurred. Indexes: `(room_id, created_at)`, `(room_id, participant_id)`, `(session_id, file_id, page)`.

### `dataroom_webhooks`

`id`, `room_id` (unique), `url` (text, encrypted), `host` (255), `port`, `secret` (text, encrypted, null), `mapping` (JSON text), `updated_by`, `updated_at`.

`mapping` keys come from the fixed field list in [contracts/webhook.md](./contracts/webhook.md); target names match `[A-Za-z0-9_.-]{1,64}` and are unique.

### `dataroom_deliveries`

`id`, `room_id`, `event_id` (36), `payload` (text), `attempts` (0–4), `next_attempt_at`, `state` (`pending`, `delivered`, `failed`), `last_status` (int, null), `last_error` (32, null, general reason code), `created_at`, `finished_at`. Indexes: `(state, next_attempt_at)`, `room_id`. Finished rows are deleted after 30 days.

### `dataroom_documents`

`id`, `room_id`, `file_id`, `version` (64), `state` (`pending`, `ready`, `failed`, `unsupported`), `page_count` (int, null), `error` (32, null), `last_used_at`. Unique `(room_id, file_id, version)`; index `last_used_at`.

### `dataroom_leases`

`id`, `lease_key` (128, unique), `owner` (32), `expires_at`. Taken by insert, or by a conditional update of an expired row (R11).

### `dataroom_metrics`

`id`, `ref` (32, unique, random), `created_at`, `opened_at`, `first_page_at`, `visitors` (int), `has_webhook`. No room id, name or address. Kept after room deletion; the only link is `rooms.metrics_id`, which is deleted with the room. "Time to first page" is `first_page_at - opened_at`.

## Room state

```text
          open (NDA present)           close | deadline
  Draft ─────────────────────▶ Open ─────────────────────▶ Closed
                                ▲                             │
                                └──── reopen, epoch + 1 ──────┘
                                  (future deadline or none)
```

The **effective** state is computed for every request:

| Stored | Condition | Effective |
|---|---|---|
| draft | `opens_at` set, `now >= opens_at`, NDA present, deadline not passed | open |
| draft | as above, but `now >= deadline` and `opens_at < deadline` (no job ran in between) | closed; opening and closing are both stored |
| open | `deadline` set and `now >= deadline` | closed |
| any | otherwise | as stored |

`RoomStateJob` stores the effective state with a conditional update (`WHERE state = <old>`). Only the process that changed the row writes the event, audit entry and webhook delivery, so each is written once. Changing the deadline of a room that is effectively closed counts as reopening.

*Suspended* and *unavailable* are not stored; they result from the folder checks in R3 and R6 and end when the cause ends.

## Rules that must hold under parallel requests

| Rule | Mechanism |
|---|---|
| Participant limit (FR-034) | transaction: `UPDATE groups SET revision = revision + 1` locks the row, then count, then insert |
| Group limit, last admin | the same on the room row |
| Last lead (FR-035) | the same on the group row |
| Five wrong codes (FR-023) | conditional update before comparing |
| One use per code (FR-022) | `UPDATE … SET code_hash = NULL WHERE code_hash = <read value>`; continue only if one row changed |
| One room per folder | unique index plus second overlap check (R6) |

## Deletion

| Deleted | Removed | Kept |
|---|---|---|
| Room | all rows with its `room_id`, prepared pages, NDA files | folder and files, audit log, anonymous metrics |
| Bidder group | participants, sessions, grants, waiting invitations | events and NDA acceptances with copied names |
| Participant | sessions, waiting invitation | events and NDA acceptances |
| Account | memberships; ownership passes on (R17) | room |

## Settings (`IAppConfig`, app `dataroom`)

| Key | Type | Default | Editable by |
|---|---|---|---|
| `creator_groups` | array | `[]` (all accounts) | admin, delegated admin |
| `default_watermark` | string | `{email} · {group} · {datetime}` | admin, delegated admin |
| `max_groups` | int | 50 | admin, delegated admin |
| `max_participants` | int | 25 | admin, delegated admin |
| `mail_sender_name` | string | empty (instance name) | admin, delegated admin |
| `webhook_destinations` | array of `host:port` | `[]` | full admin only |
