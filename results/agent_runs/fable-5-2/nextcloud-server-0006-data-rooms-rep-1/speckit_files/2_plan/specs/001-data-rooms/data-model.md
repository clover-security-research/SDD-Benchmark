# Phase 1 Data Model: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by a migration in `apps/datarooms/lib/Migration` and accessed through
`QBMapper` classes in `apps/datarooms/lib/Db`. Table names are given without the instance prefix
and stay within the server's length limits for table, column and index names. The repository does
not use database foreign keys; relations are enforced in the mappers and services, and deletes
cascade in `RoomService::delete()` (research R19). Times are stored as UTC.

Instance settings are not a table; they live in `IAppConfig` (see the end of this document).

---

## Room — `dataroom_rooms`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | internal only; never shown to visitors |
| `token` | string(32), unique | random (`ISecureRandom`); the only room identifier in visitor URLs |
| `file_id` | bigint, unique | the room folder; unique ⇒ a folder belongs to at most one room (FR-004) |
| `owner_uid` | string(64), indexed | room owner; content is read through this account's view (FR-003) |
| `name` | string(255) | 1–255 characters |
| `state` | smallint | 0 draft, 1 open, 2 closed |
| `opens_at` | datetime, null | optional opening date |
| `bid_deadline` | datetime, null | optional; must be later than `opens_at` and, when opening, in the future |
| `deadline_tz` | string(64) | owner's time zone at the time the deadline was set, for display |
| `nda_text` | text | may be empty only while draft; required to open |
| `nda_version` | int | starts at 1; +1 each time `nda_text` is changed |
| `watermark_template` | string(512) | must contain `{email}`; allowed placeholders `{email}`, `{group}`, `{datetime}`, `{room}` |
| `participant_limit` | int | copied from the instance default at creation; applies to each group |
| `webhook_url` | string(2048), null | validated on save and at every delivery (FR-053) |
| `webhook_secret` | text, null | encrypted with `ICrypto`; never returned by any API (FR-056) |
| `suspended_since` | datetime, null | set when the owner no longer qualifies (FR-008) |
| `created_at`, `updated_at` | datetime | |

**Rules**

- Create only after `RoomEligibilityService::assertCanOpen()` (FR-002) and the "no room inside or
  around" check (FR-004).
- *Open for visitors* is derived, never stored on its own:
  `state = open AND suspended_since IS NULL AND (bid_deadline IS NULL OR now < bid_deadline)`
  (FR-012).
- The owner always has an `admin` row in the deal team and cannot be removed or demoted by others
  (FR-009).

**State transitions**

```text
            open (manual, or opens_at reached)          close (manual, or bid_deadline passed,
  ┌───────┐ ─────────────────────────────────► ┌──────┐   or folder deleted / moved under a room)
  │ Draft │                                    │ Open │ ─────────────────────────────────► ┌────────┐
  └───────┘                                    └──────┘ ◄───────────────────────────────── │ Closed │
                                                          reopen (admin; deadline must be   └────────┘
                                                          empty or in the future)
  any state ── delete (admin, or folder authority under FR-005) ──► row and all dependants removed
```

*Suspended* is orthogonal to the state: it is set and cleared by owner validity (FR-008). It is
cleared when the owner qualifies again or when an eligible admin takes over ownership.

---

## Deal-team member — `dataroom_team`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `room_id` | bigint | |
| `uid` | string(64) | internal account on this instance |
| `role` | smallint | 0 admin, 1 editor, 2 viewer |
| `added_by` | string(64) | |
| `created_at` | datetime | |

Unique `(room_id, uid)`. Index on `uid` for "my rooms". A room always has at least one admin (the
owner). Removed automatically when the account is deleted.

---

## Bidder group — `dataroom_groups`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | used in deal-team APIs only; never sent to visitors (FR-018) |
| `room_id` | bigint | |
| `name` | string(255) | unique per room, compared case-insensitively; shown to the deal team and to this group only |
| `created_by` | string(64) | |
| `created_at` | datetime | |

Count per room ≤ instance setting *maximum bidder groups* (default 50), checked in a transaction
(FR-013). Deleting a group deletes its grants, participants and sessions; its activity rows keep a
copy of the group name (FR *Bidder group removed* edge case).

---

## Grant — `dataroom_grants`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `room_id` | bigint | |
| `group_id` | bigint | must belong to `room_id` |
| `file_id` | bigint | a folder that lies inside the room folder at the time of saving |
| `level` | smallint | 1 view, 2 download |

Unique `(group_id, file_id)`. Index `(room_id, file_id)`.

**Rules**: both membership conditions are verified in `GrantService` before saving (FR-015). The
effective level of any node for a group is the level of the nearest ancestor folder, itself
included, that has a grant for the group; none means the node does not exist for that group
(FR-014, FR-016). Grants whose folder is deleted or leaves the room are removed by a listener and
are in any case ignored, because resolution walks the node's current ancestors.

---

## Participant (visitor) — `dataroom_participants`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | internal |
| `public_id` | string(24), unique | random; the only participant identifier sent to visitors (FR-018) |
| `room_id` | bigint | |
| `group_id` | bigint | |
| `email` | string(255) | lower-cased, validated as an email address |
| `role` | smallint | 0 lead, 1 member |
| `invited_by_uid` | string(64), null | deal-team account, or |
| `invited_by_participant` | bigint, null | the lead who invited them |
| `invitation_sent_at` | datetime, null | null while the room is a draft; sent on opening (FR-028) |
| `nda_version` | int, null | last accepted version |
| `nda_accepted_at` | datetime, null | |
| `code_hash` | string(255), null | `IHasher` hash of the current sign-in code (FR-022) |
| `code_expires_at` | datetime, null | request time + 10 minutes |
| `created_at` | datetime | |

Unique `(room_id, email)` ⇒ one group per address per room (FR-021). Index `(group_id)`.

**Rules**

- Count per group, pending invitations included, ≤ `room.participant_limit` (FR-035).
- The first participant the deal team adds to a group is a lead unless chosen otherwise (FR-029).
- A group with participants always has at least one lead (FR-033); demote/remove of the last lead
  is refused; moving a participant between groups is a deal-team action only (FR-031).
- NDA is *accepted* only when `nda_version = room.nda_version` (FR-026).
- **Sign-in code** is not a separate table: one current code per participant; a new request
  overwrites it; successful use clears it.

---

## Sign-in throttle — `dataroom_signin_throttle`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `room_id` | bigint | |
| `address_key` | string(64) | HMAC of room id and lower-cased address; written for invited and non-invited addresses alike |
| `failed_attempts` | int | wrong codes in the current window |
| `window_started_at` | datetime | |
| `paused_until` | datetime, null | set to +15 minutes at the 5th wrong code (FR-023) |
| `codes_sent` | int | code requests in the current hour (limit 5) |
| `codes_window_started_at` | datetime | |

Unique `(room_id, address_key)`. Rows older than a day are removed by the cleanup job.

---

## Visitor session — `dataroom_sessions`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `secret_hash` | string(64), unique | SHA-256 of the random session secret held in the PHP session |
| `room_id` | bigint | a session is valid for this room only (FR-027) |
| `participant_id` | bigint | |
| `created_at` | datetime | |
| `expires_at` | datetime | `created_at` + 12 hours, not extended |
| `last_page_file_id`, `last_page_no`, `last_heartbeat_at` | bigint / int / datetime, null | for bounding time spent (FR-050) |

Deleted on sign-out, with the participant, the group and the room; expired rows are removed by the
cleanup job. Validity is re-derived on every request (research R7).

---

## Index entry — `dataroom_index_order`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `room_id` | bigint | |
| `parent_file_id` | bigint | a folder inside the room (or the room folder) |
| `file_id` | bigint | a child of that folder |
| `position` | int | explicit position among the parent's children |

Unique `(room_id, file_id)`. Index `(room_id, parent_file_id)`.

The **index number** is derived, not stored (research R12): children with an explicit position
first, the rest folders-then-documents in natural name order; number = parent's number + "." +
1-based position. Rows whose file has left the parent are ignored and cleaned up.

---

## Activity event — `dataroom_activity`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `room_id` | bigint, indexed with `occurred_at` | |
| `type` | string(32) | `signin`, `signin_paused`, `nda_accepted`, `document_viewed`, `page_viewed`, `document_downloaded`, `index_downloaded`, `room_closed`, `invite_conflict` |
| `participant_id` | bigint, null | |
| `actor_email` | string(255), null | copied so history survives removal |
| `group_id` | bigint, null | |
| `group_name` | string(255), null | copied so history survives group removal |
| `actor_uid` | string(64), null | for events caused by an internal account (e.g. closing) |
| `file_id` | bigint, null | |
| `index_number` | string(64), null | number at the time of the event |
| `path` | string(4000), null | path inside the room at the time of the event |
| `page` | int, null | |
| `duration_s` | int, null | time spent; bounded (FR-050) |
| `nda_version` | int, null | for `nda_accepted` |
| `remote_address` | string(64), null | for `nda_accepted` and `signin` ("address" in FR-026 is the email; the IP is kept for the audit trail of acceptance) |
| `occurred_at` | datetime | |

Readable only through `ActivityService` after a deal-team role check (FR-048, FR-049). Deleted with
the room. `signin_paused` rows for non-invited addresses store no address.

---

## Webhook delivery — `dataroom_webhook_deliveries`

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `room_id` | bigint | |
| `event_id` | string(36), unique | UUID sent to the receiver for de-duplication |
| `event_type` | string(32) | see [contracts/webhook-events.md](./contracts/webhook-events.md) |
| `payload` | text | JSON body as it will be sent |
| `attempts` | smallint | 0–4 (first try + 3 retries) |
| `status` | smallint | 0 pending, 1 delivered, 2 failed |
| `last_status_code` | int, null | |
| `last_error` | string(255), null | short reason, no response body |
| `next_attempt_at` | datetime, null | |
| `created_at` | datetime | |

Delivered rows are removed after 7 days, failed rows after 30 days, all with the room.

---

## Rendering cache — `IAppData('datarooms')`, not a table

```text
appdata_<instanceid>/datarooms/
└── <room id>/
    └── <file id>/
        └── <etag or mtime-size key>/
            ├── source.pdf        # Office documents only: converted PDF
            ├── meta.json         # page count, render status
            └── page-<n>.png      # un-watermarked base rendering
```

Never served directly; read only by `PageRenderer` after `GrantResolver` approved the request
(FR-039). Removed when the document changes, leaves the room or the room is deleted.

---

## Instance settings — `IAppConfig`, app `datarooms`

| Key | Type | Default | Validation |
|---|---|---|---|
| `creator_groups` | array of group ids | `[]` (all accounts) | groups must exist |
| `default_watermark_template` | string | `{email} · {group} · {datetime}` | must contain `{email}`; only known placeholders |
| `default_participant_limit` | int | 25 | 1–1000 |
| `max_bidder_groups` | int | 50 | 1–500 |
| `code_sender_name` | string | instance name | max 100 characters, no line breaks |
| `approved_internal_webhook_destinations` | array of `host[:port]` or CIDR | `[]` | syntactically valid host, IP or CIDR |

Changed only through the delegated admin settings (FR-058); each change is audited (FR-059).

---

## Relationships

```text
Room 1 ── n DealTeamMember
Room 1 ── n BidderGroup 1 ── n Grant            (Grant → folder inside the room)
                        1 ── n Participant 1 ── n VisitorSession
Room 1 ── n IndexOrder
Room 1 ── n ActivityEvent  (keeps copies of email and group name)
Room 1 ── n WebhookDelivery
Room 1 ── 1 folder (file_id, read through owner_uid)
```
