# Data Model: Data Rooms

**Feature**: `001-data-rooms` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by an app migration in `apps/datarooms/lib/Migration/` using `ISchemaWrapper`. Table names stay within Nextcloud's 27-character limit (with the `oc_` prefix the limit is 30). Entities are `OCP\AppFramework\Db\Entity` subclasses with `QBMapper` mappers in `apps/datarooms/lib/Db/`.

Conventions:

- `id`: internal `bigint` auto-increment primary key. **Never sent to any client.**
- `public_id`: `string(24)`, random alphanumeric from `ISecureRandom` (R-05), unique. The only identifier used in URLs and API payloads.
- Times: `bigint` Unix timestamps (UTC). Time zone kept separately where needed.
- Emails: stored normalised (trimmed, lower-cased) and validated with `IMailer::validateMailAddress()`.

---

## Room — `datarooms_rooms`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | internal |
| public_id | string(24) unique | used in deal-team URLs and the visitor URL `/r/{public_id}` |
| file_id | bigint unique | room folder file id (FR-003: one room per folder) |
| share_id | string(64) | full share id (`ocinternal:<n>`) of the room's link share (R-02) |
| name | string(255) | required, 1–255 chars |
| state | smallint | 0 Draft, 1 Open, 2 Closed |
| unavailable | boolean | set when folder or share is gone (R-15) |
| opens_at | bigint null | optional scheduled opening |
| deadline_at | bigint | bid deadline, must be > now and > opens_at when set |
| deadline_tz | string(64) | IANA time zone (A-10), default owner's time zone |
| nda_text | text | required to open the room |
| nda_version | int | starts at 1, +1 on each published change |
| watermark_template | string(512) | must contain `{email}`; allowed placeholders `{email}` `{group}` `{datetime}` `{room}` |
| owner_uid | string(64) | room owner; always also a deal-team admin |
| order_revision | int | incremented on reorder; part of index cache key |
| webhook_url | string(2048) null | |
| webhook_secret | text null | `ICrypto`-encrypted, write-only (A-9) |
| webhook_last_status | int null | last HTTP status, 0 = network error |
| webhook_last_at | bigint null | |
| created_by | string(64) | opener |
| created_at / updated_at | bigint | |

**Validation**: name non-empty; deadline in the future and after `opens_at`; template contains `{email}` and only known placeholders; folder is a `Folder` the creator may share (R-02); no ancestor or descendant room (R-04).

**State transitions**:

```text
            open (manual or opens_at reached by RoomStateJob)
  Draft ───────────────────────────────────────────────► Open
                                                          │  close (manual, or deadline reached)
                                                          ▼
                                    reopen (admin;     Closed
                          Open ◄─────────────────────── requires deadline in the future)
```

- Visitor access requires `state = Open AND now < deadline_at AND unavailable = false` (effective state, R-06).
- Reopen requires a new future deadline when the old one has passed.
- Delete is allowed in any state (FR-006): removes the room's link share and every row in all tables below for this room; render cache entries for the room are scheduled for cleanup. Files are untouched.

## Deal-team member — `datarooms_members`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint FK → rooms.id | |
| user_id | string(64) | internal account |
| role | smallint | 0 admin, 1 editor, 2 viewer |
| added_by | string(64) | |
| added_at | bigint | |

Unique `(room_id, user_id)`. Invariants: the owner is always an admin; a room always has ≥ 1 admin; the owner cannot be removed or demoted before ownership is transferred. Account deletion (`UserDeletedEvent`) removes membership; if the owner is deleted, ownership passes to the longest-standing remaining admin and the room is flagged for *Reconnect folder* if its share disappeared.

## Bidder group — `datarooms_groups`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| public_id | string(24) unique | |
| room_id | bigint FK | |
| name | string(255) | unique per room (case-insensitive); visible to the deal team and that group only |
| participant_limit | int | default from app config `default_participant_limit` (25) |
| created_at | bigint | |

Limit: count per room ≤ app config `max_bidder_groups` (50), checked inside the creating transaction (US2-4). Deletion cascades to grants and participants (participants become `removed`, rows kept for activity attribution), and ends their sessions on next request.

## Grant — `datarooms_grants`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint FK | |
| group_id | bigint FK → groups.id | |
| file_id | bigint | folder or document inside the room folder |
| level | smallint | 1 View, 2 Download |

Unique `(group_id, file_id)`. `file_id` must resolve inside the room root at write time.

**Effective access for group G on node N** (single implementation in `GrantResolver`, R-09):

1. Walk from N up to the room root; the first node with a grant for G gives the level (View/Download).
2. If none, but some descendant of N has a grant for G, N is a **container**: visible in tree/index/path, only its visible children are listed, not downloadable, no viewer.
3. Otherwise N is **invisible**: every path responds as non-existent (FR-012, FR-016).

## Participant (visitor) — `datarooms_participants`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| public_id | string(24) unique | |
| room_id | bigint FK | |
| group_id | bigint FK | |
| email | string(254) | normalised |
| role | smallint | 0 member, 1 lead |
| status | smallint | 0 active, 1 removed |
| invited_by_type | smallint | 0 deal-team user, 1 participant (lead) |
| invited_by | string(64) | user id or participant public id |
| invited_at | bigint | |
| removed_at | bigint null | |
| last_signin_at | bigint null | |

Unique `(room_id, email)` → FR-035 / A-14 (one group per address per room). Re-inviting a removed address reactivates the row (a deal-team admin may place it in another group; a lead only into their own). Active participant count per group ≤ `participant_limit` (FR-034), checked in the inviting transaction.

**State**: `active ──remove──► removed ──re-invite──► active`. Removal takes effect on the next request (R-06).

## NDA acceptance — `datarooms_nda_accepts`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| participant_id | bigint FK | |
| nda_version | int | |
| email | string(254) | address at acceptance time |
| accepted_at | bigint | |

Unique `(participant_id, nda_version)`. Gate: a visitor needs a row for the room's current `nda_version`.

## Sign-in state — `datarooms_signin`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint FK | |
| email_hash | string(64) | HMAC-SHA256(instance secret, room_id + normalised email) |
| code_hash | string(255) null | `IHasher` hash; null when no valid code |
| code_expires_at | bigint null | issued_at + 600 |
| failed_count | int | wrong codes in current window |
| window_started_at | bigint null | |
| locked_until | bigint null | now + 900 after the 5th failure |
| updated_at | bigint | |

Unique `(room_id, email_hash)`. Rows may exist for uninvited addresses (failure counting must behave identically, FR-022) and are removed by `CleanupJob` after 24 h of inactivity. A new code replaces the previous one; success clears `code_hash`, `failed_count`.

## Node (index entry) — `datarooms_nodes`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| public_id | string(24) unique | how visitors and the API address a folder/document |
| room_id | bigint FK | |
| file_id | bigint | |
| sort_order | int null | manual position among siblings; null = after ordered items, natural name sort |

Unique `(room_id, file_id)`. Rows are created lazily when the index is computed. Rows whose file left the room are ignored and purged by `CleanupJob`.

**Derived (not stored) index entry**: `{node public_id, number (e.g. "4.2.7"), path, name, type, size, mtime (upload date), effective level}`; full-room numbering for the deal team, renumbered over visible siblings for a group (A-7). Cached per room under key `index/<room>/<root etag>/<order_revision>` in the distributed cache.

## Room event — `datarooms_events`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint FK | |
| type | smallint | signin, nda_accepted, document_viewed, page_viewed, document_downloaded, index_downloaded, room_opened, room_closed |
| participant_id | bigint null | visitor actor |
| group_id | bigint null | visitor's group at event time |
| user_id | string(64) null | deal-team actor (viewer usage, A-15) |
| file_id | bigint null | |
| node_name | string(255) null | name at event time |
| index_full | string(64) null | full-room number at event time |
| index_group | string(64) null | number shown to the actor's group |
| page | int null | |
| view_id | string(24) null | groups page events of one viewing session |
| duration_s | int null | time spent (beacons, capped) |
| created_at | bigint | |

Index `(room_id, created_at)` and `(room_id, participant_id)`. Retained for the room's life, deleted with the room (A-18). Never readable by visitors (FR-056).

## Webhook delivery (queued job argument, not a table)

`WebhookDeliveryJob` argument: `{room_id, event_id, attempt}`; payload rebuilt from `datarooms_events` at send time. Attempts at 0, +5, +10, +15 min; dropped after the 4th attempt fails (R-14).

## Render cache (IAppData, not a table)

`appdata_<instance>/datarooms/render/<fileId>-<etag>/<width>/<page>.png` and `.../pdf/<fileId>-<etag>.pdf`. Un-watermarked only; never served directly (A-4).

## App configuration (IAppConfig, lexicon-declared)

| Key | Type | Default |
|---|---|---|
| create_groups | array of group ids | `[]` (= all accounts) |
| default_watermark_template | string | `{email} · {group} · {datetime}` |
| default_participant_limit | int | 25 |
| max_bidder_groups | int | 50 |
| code_email_sender_name | string | instance name (theming) |
| webhook_allowed_private_origins | array of origins | `[]` |

## Relationships

```text
Room 1─* Member
Room 1─* BidderGroup 1─* Grant
                     1─* Participant 1─* NdaAcceptance
Room 1─* SignIn
Room 1─* Node
Room 1─* Event *─0..1 Participant
Room 1─1 link share (core oc_share, via share_id)
Room 1─1 folder (core oc_filecache, via file_id)
```
