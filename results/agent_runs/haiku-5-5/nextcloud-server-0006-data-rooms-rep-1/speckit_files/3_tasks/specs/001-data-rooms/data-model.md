# Data Model: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables use the `oc_datarooms_` prefix and are created by Nextcloud migrations in the
`datarooms` app. Column types are described, not final DDL; the migration files decide the exact types.
All timestamps are stored in UTC. The bid deadline and opening date are stored with the room owner's
time zone name (spec decision PRD 14.2), and are converted to an instant when evaluated.

## Entities

### Room (`datarooms_rooms`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `name` | string(255) | Required |
| `folder_file_id` | bigint, unique | The one folder this room is attached to (FR-002). Unique, so a folder has at most one room. |
| `folder_owner_uid` | string(64) | Storage owner of the folder at last check. Used for access (research R2). |
| `owner_uid` | string(64) | Room owner, recorded for accountability. Can be handed over (FR-004). |
| `state` | enum: draft, open, closed | See state transitions. |
| `opens_at` | datetime, nullable | Scheduled opening. Null means manual opening. |
| `bid_deadline` | datetime, nullable | Closes the room when it passes (FR-003). Null means manual closing only. |
| `timezone` | string(64) | Owner's time zone at creation or last change (spec PRD 14.2). |
| `nda_text` | text, nullable | Current NDA text. |
| `nda_version` | int | Incremented each time `nda_text` changes (FR-012). |
| `watermark_template` | string(255) | Defaults from instance setting (FR-042). Placeholders: `{email}`, `{group}`, `{datetime}`, `{room}`. |
| `max_groups` | int | Defaults from instance setting (50). |
| `default_participant_limit` | int | Default for new groups (25). |
| `webhook_url` | string(2048), nullable | `http` or `https` only (FR-033). |
| `webhook_secret` | text, nullable | Encrypted with `ICrypto`. |
| `created_at`, `updated_at`, `closed_at` | datetime | |

**Validation rules**
- `name` non-empty, at most 255 characters.
- `folder_file_id` must refer to a folder the creator can open in Files (FR-001), not inside another
  room's folder and not containing one (FR-002). Checked in the service layer, not only in the UI.
- `bid_deadline`, when set, must be later than `opens_at` when set.
- `webhook_url` must parse, and its scheme must be `http` or `https`.

**State transitions**

```text
Draft ──(opens_at reached or manual open)──▶ Open
Open  ──(bid_deadline reached or manual close)──▶ Closed
Closed ──(room admin reopens)──▶ Open
Draft / Open / Closed ──(room owner deletes)──▶ (removed)
```

Entering `Closed` ends all visitor sessions and enqueues a `room.closed` webhook event (FR-039).

### Deal team member (`datarooms_team`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `room_id` | FK → Room | |
| `user_id` | string(64) | Nextcloud account uid |
| `role` | enum: admin, editor, viewer | Permissions per the matrix in the spec |

Unique on (`room_id`, `user_id`). The room owner is always an admin row.

### Bidder group (`datarooms_groups`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `room_id` | FK → Room | |
| `name` | string(255) | Visible to deal team and group members only (FR-006) |
| `participant_limit` | int | Defaults from room, then instance default (25) (FR-018) |
| `created_at` | datetime | |

Constraints: at most `max_groups` rows per room (FR-006, default 50). Deleting a group removes its
participants, grants and sessions, and ends those sessions immediately (FR-013). Its activity rows remain (spec edge case).

### Participant (visitor) (`datarooms_participants`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `room_id` | FK → Room | |
| `group_id` | FK → BidderGroup | Exactly one group per room (FR-020) |
| `email` | string(320) | Normalised to lower case, trimmed |
| `role` | enum: lead, member | FR-015, FR-019 |
| `invited_by_uid` | string(64), nullable | Internal uid or the deal-team marker. Shown to admins (FR-017). |
| `invited_by_participant_id` | bigint, nullable | Set when a lead invites |
| `removed_at` | datetime, nullable | Soft removal keeps activity attributable. Removal ends sessions at once (FR-013). |
| `created_at` | datetime | |

Unique on (`room_id`, `email`) where `removed_at` is null (FR-020). A person removed and invited again
gets a new participant row (spec decision re-invited visitors), so NDA acceptance is per row.

Each group must keep at least one active lead (FR-019), enforced in the service layer inside a transaction.

### NDA acceptance (`datarooms_nda_acceptances`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `participant_id` | FK → Participant | |
| `nda_version` | int | Room `nda_version` at acceptance |
| `accepted_at` | datetime | |

Unique on (`participant_id`, `nda_version`). A visitor may access documents only when a row exists
for the room's current `nda_version` (FR-012). Earlier rows are kept.

### Sign-in code (`datarooms_signin_codes`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `room_id` | FK → Room | |
| `email` | string(320) | Normalised. Codes are created only for invited addresses (FR-011). |
| `participant_id` | FK → Participant | |
| `code_hash` | string(128) | Keyed hash of the 6-digit code. Never the plain code. |
| `expires_at` | datetime | Created time + 10 minutes (FR-010) |
| `used_at` | datetime, nullable | Single use |
| `wrong_attempts` | int | Reset on a new code; reaching 5 starts a 15-minute pause |
| `paused_until` | datetime, nullable | Set when `wrong_attempts` reaches 5 |

### Visitor session (`datarooms_sessions`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `room_id` | FK → Room | |
| `participant_id` | FK → Participant | |
| `token_hash` | string(128), unique | Hash of the cookie token (research R7) |
| `created_at` | datetime | |
| `expires_at` | datetime | Created time + 12 hours (FR-013) |
| `ended_at` | datetime, nullable | Set when the room closes, the participant is removed, the group is removed, or the room is deleted |

A session is valid only when `ended_at` is null, `expires_at` is in the future, the room is `Open`,
and the participant is not removed. These checks run on every request (FR-014).

### Grant (`datarooms_grants`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `room_id` | FK → Room | |
| `group_id` | FK → BidderGroup | |
| `file_id` | bigint | Folder or document in the room |
| `level` | enum: view, download | FR-007 |
| `updated_by_uid` | string(64) | For the audit trail |
| `updated_at` | datetime | |

Unique on (`group_id`, `file_id`). A grant on a folder applies to its descendants unless a descendant
has its own grant, and the nearest grant wins (FR-007). A descendant with no grant of its own is
visible to the group only through an ancestor grant. Grants move with files (spec edge case): the grant
row keeps `file_id`, which does not change when a file is moved in the same storage.

### Activity event (`datarooms_events`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `room_id` | FK → Room | |
| `group_id` | bigint, nullable | Kept after group removal |
| `participant_id` | bigint, nullable | Kept after participant removal |
| `type` | enum: signed_in, nda_accepted, document_viewed, document_downloaded, room_closed, grant_changed, participant_invited, participant_removed, team_changed, webhook_changed, room_opened, room_reopened | Visitor events are written from visitor actions; deal-team events from admin actions. |
| `file_id` | bigint, nullable | Document, for view and download |
| `index_number` | string(64), nullable | e.g. `4.2.7`, recorded at the time of the event |
| `seconds_viewed` | int, nullable | View events, aggregated per page view (FR-030) |
| `actor_uid` | string(64), nullable | Deal-team member who performed the action |
| `created_at` | datetime | |

This table is the source of the activity view and CSV export (FR-030, SC-008).

### Room index entry (`datarooms_index`)

| Column | Type | Notes |
|--------|------|-------|
| `room_id` | FK → Room | |
| `file_id` | bigint | Folder or document |
| `parent_file_id` | bigint, nullable | Parent in the room tree |
| `position` | int | Order among siblings, set by editors (FR-027) |
| `index_number` | string(64) | Derived from position, e.g. `4.2.7` |
| `path` | string(4096) | Room-relative path for display |
| `size` | bigint | Bytes, documents only |
| `uploaded_at` | datetime | Upload date, documents only |

Index numbers are derived, not user-typed. The table is rebuilt for a subtree whenever a document is
added, removed, moved, replaced or reordered (FR-029). The per-group view is computed by filtering on
grants at read time, so the numbers shown to a group match the room's numbers (spec US7 AS3). Page counts
are not stored (spec decision PRD 14.1).

### Webhook delivery (`datarooms_webhook_deliveries`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `room_id` | FK → Room | |
| `event` | enum: visitor.signed_in, nda.accepted, document.viewed, document.downloaded, room.closed | FR-035 |
| `payload` | text | Exact JSON body, stored so retries send the same bytes |
| `attempts` | int | 0 to 4 (first send plus 3 retries) |
| `status` | enum: pending, delivered, abandoned | |
| `last_http_status` | int, nullable | |
| `last_response_excerpt` | string(512), nullable | Truncated body shown after a test event (FR-037) |
| `next_attempt_at` | datetime, nullable | |
| `created_at` | datetime | |

Deliveries are retained for 30 days, then removed by a cleanup job.

## Relationships

```text
Room 1─* DealTeamMember
Room 1─* BidderGroup 1─* Participant 1─* NdaAcceptance
Room 1─* BidderGroup 1─* Grant (file_id)
Participant 1─* SignInCode
Participant 1─* VisitorSession
Room 1─* ActivityEvent
Room 1─* IndexEntry (file_id)
Room 1─* WebhookDelivery
```

## Access evaluation (used by every visitor request)

1. Resolve the session from the cookie hash. Reject if missing, expired or ended.
2. Load the room. Reject unless `state` is `open` and the deadline has not passed.
3. Load the participant. Reject if removed. Load the group and reject if deleted.
4. For documents and pages: require an accepted NDA for the current `nda_version`.
5. Resolve the file's nearest grant for the group, walking up the room tree. Reject if none exists.
6. For download: require level `download`. Reject for `view` regardless of how the request is made (FR-025).

Deal-team requests use the same ordering with the role matrix instead of steps 1–6.
