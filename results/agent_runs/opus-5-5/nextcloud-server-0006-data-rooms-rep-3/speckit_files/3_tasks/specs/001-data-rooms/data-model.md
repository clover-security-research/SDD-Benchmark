# Data Model: Data Rooms

**Feature**: `001-data-rooms` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All tables are created by a single migration `apps/datarooms/lib/Migration/Version1000Date2026121200000.php`
(`SimpleMigrationStep`). Table names use the `dr_` prefix to stay well under the 27-character
limit (Oracle-safe incl. `oc_`). Entities extend `OCP\AppFramework\Db\Entity`; mappers extend
`QBMapper`. Timestamps are unix seconds (`BIGINT`), UTC.

## Entity relationship overview

```text
dr_rooms 1─* dr_members          (deal team, internal accounts)
dr_rooms 1─* dr_ndas             (NDA versions)
dr_rooms 1─* dr_groups 1─* dr_grants          (file_id → level)
                     1─* dr_participants 1─1 dr_codes
                                         1─* dr_sessions
dr_rooms 1─* dr_positions        (index order)
dr_rooms 1─* dr_events           (activity, snapshots)
filecache.fileid ◄── dr_rooms.file_id, dr_grants.file_id, dr_positions.file_id (no FK; resolved via backing user)
```

Deleting a room deletes all dependent rows in one transaction (FR-007); no DB-level FKs, following
the server convention.

---

## dr_rooms — Data room

| Column | Type | Notes |
|---|---|---|
| id | bigint PK autoinc | internal id (deal-team OCS routes) |
| token | string(32) unique | public visitor address `/apps/datarooms/r/{token}`; `ISecureRandom` alphanumeric |
| file_id | bigint, unique index | room root folder; one room per folder (FR-002) |
| owner_uid | string(64) | current owner; must be a room admin |
| created_by | string(64) | original creator (audit, display) |
| name | string(255) | plain text |
| state | smallint | 0 Draft, 1 Open, 2 Closed |
| unavailable_reason | string(32) null | `folder_deleted`, `no_backing_user`; set by health checks |
| opens_at | bigint null | scheduled opening |
| deadline_at | bigint null | bid deadline (UTC) |
| deadline_tz | string(64) null | IANA zone of owner when set |
| nda_version | int | current version in `dr_ndas` (0 = none yet; room cannot open without NDA) |
| watermark_template | string(255) | default from admin setting |
| webhook_url | string(2048) null | http/https only |
| webhook_secret | text null | `ICrypto::encrypt()`; never returned |
| webhook_status | string(16) null | `ok`, `failed` |
| webhook_status_at | bigint null | |
| positions_version | int | bumped on reorder (index cache key) |
| created_at / updated_at | bigint | |

**Validation**: name 1–255 chars; `deadline_at > now` when set or reopened; `opens_at < deadline_at`
when both set; webhook scheme `http|https`, host validated per R11 at save.
Creation preconditions (FR-001/002): caller in allowed groups, node is a folder, caller has
`PERMISSION_SHARE`, no room on `file_id`, no room whose root is an ancestor or descendant
(checked with `filecache.path` prefix queries for the storage of the node, plus walking parents).

**State transitions**:

```text
          open (manual | opens_at reached; requires nda_version>0)
 Draft ───────────────────────────────► Open
   ▲                                     │ close (manual | deadline_at reached) → room.closed event
   │                                     ▼
   └──────(not allowed)             Closed ──reopen (admin, new deadline_at > now)──► Open
 delete: allowed from any state (rows + page cache removed; folder untouched)
```

`unavailable_reason` is orthogonal: when set, visitors get *Room not open*; admins see the problem.

## dr_members — Deal-team member

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | index |
| user_id | string(64) | unique (room_id, user_id) |
| role | smallint | 1 admin, 2 editor, 3 viewer |
| added_by | string(64) | |
| added_at | bigint | |

**Rules**: ≥1 admin always (last admin cannot be removed/demoted); owner must have role admin;
ownership transfer only to another admin; adding requires acting admin to have share permission
on the folder (FR-006). A user who is a deal-team member cannot also be a participant (participants
are emails; the UI warns when an email matches an instance account but does not link them).

## dr_ndas — NDA version

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | unique (room_id, version) |
| version | int | 1, 2, … |
| text | text | plain text, displayed as text |
| created_by | string(64) | |
| created_at | bigint | |

New row only when text differs from the current version.

## dr_groups — Bidder group

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | never accepted from visitor requests |
| room_id | bigint | index |
| name | string(255) | unique (room_id, name) |
| participant_limit | int null | null = instance default; max = instance maximum |
| created_at | bigint | |

**Rules**: count per room ≤ `max_groups_per_room` (default 50, FR-009). Delete removes its grants,
participants, codes and sessions.

## dr_grants — Grant

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | |
| group_id | bigint | unique (group_id, file_id) |
| file_id | bigint | must be a folder inside the room (incl. root) |
| level | smallint | 1 View, 2 Download |

**Effective level** for node *n* and group *g*: nearest ancestor-or-self folder of *n* with a grant
for *g* (files use their parent folder). None → not visible (FR-010/011).

## dr_participants — Participant (visitor)

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | |
| group_id | bigint | index |
| email | string(255) | lower-cased, validated with `IMailer::validateMailAddress`; unique (room_id, email) (FR-025) |
| role | smallint | 1 lead, 2 member |
| invited_by_type | smallint | 1 deal team (uid), 2 participant (id) |
| invited_by | string(255) | uid or participant email snapshot |
| invited_at | bigint | |
| nda_version | int null | last accepted |
| nda_accepted_at | bigint null | |
| last_sign_in_at | bigint null | |

**Rules**: first participant of a group is lead; a group keeps ≥1 lead (demote/remove of last lead
refused unless group is deleted); participant count per group ≤ effective limit (FR-024).

## dr_codes — Sign-in code

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| participant_id | bigint unique | one live code per participant |
| code_hash | string(255) null | `IHasher`; null after use |
| expires_at | bigint | now + 600 |
| failed_attempts | int | reset on success |
| locked_until | bigint null | now + 900 at 5 failures |
| sent_at | bigint | |

## dr_sessions — Visitor session

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| token_hash | string(64) unique | sha256 of token held in `ISession` |
| participant_id | bigint | index; deleted with participant |
| room_id | bigint | |
| created_at | bigint | |
| expires_at | bigint | created_at + 43200 (absolute, FR-019) |

## dr_positions — Index order

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | |
| file_id | bigint | unique (room_id, file_id) |
| position | int | order among siblings |

**Index entry** (computed, not stored; cached per R9): `{ number: "4.2.7", fileId, path, isFolder,
size, uploadedAt (mtime) }`.

## dr_events — Room event

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| room_id | bigint | index (room_id, created_at) |
| type | string(32) | `visitor.signed_in`, `nda.accepted`, `document.viewed`, `page.viewed`, `document.downloaded`, `index.downloaded`, `room.opened`, `room.closed` |
| group_id | bigint null | filter key |
| participant_id | bigint null | filter key |
| actor_uid | string(64) null | deal-team actor for room events |
| email | string(255) null | snapshot (SC-005) |
| group_name | string(255) null | snapshot |
| file_id | bigint null | |
| index_number | string(64) null | snapshot |
| page | int null | |
| duration_ms | int null | page/document time spent |
| nda_version | int null | for `nda.accepted` |
| created_at | bigint | |

Preview-as-group sessions never write rows (FR-013). Rows deleted with the room (retention).

---

## Non-table state

| Store | Key | Content |
|---|---|---|
| `IAppConfig` (`datarooms`) | `create_groups` (json array, empty = all), `default_watermark`, `default_participant_limit` (25), `max_participant_limit`, `max_groups_per_room` (50), `mail_sender_name`, `webhook_local_allowlist` (json array of hosts) | admin settings (FR-048) |
| `IAppData` (`datarooms`) | `pages/<fileId>/<etag>/meta.json`, `<page>-<width>.jpg` | un-watermarked renderings (FR-030/034) |
| `ICache` distributed | `datarooms/index/<roomId>/<rootEtag>/<positionsVersion>` | computed index |
| `ISession` | `datarooms.visitor.<roomToken>` | plain visitor session token |
| Job list | `WebhookDeliveryJob` args `{roomId, eventId, attempt}` | payload rebuilt from `dr_events` at send time |
