# Data Model: Data Rooms

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables use the `oc_data_rooms_` prefix and are created by the app's migrations in `apps/data_rooms/lib/Migration`. Column names are illustrative for planning; exact types follow the conventions of existing apps' migrations. Identifiers are integers unless marked otherwise. Times are UTC.

## Entities

### Room (`data_rooms_rooms`)

| Field | Notes |
|---|---|
| `id` | Primary key |
| `name` | Shown to everyone who may see the room |
| `folder_file_id` | The folder turned into the room (FR-001). Unique: a folder belongs to at most one room (FR-002) |
| `owner_uid` | Folder owner whose storage is read (R2). Changes only through ownership handover |
| `creator_uid` | Account that created the room |
| `state` | `draft`, `open` or `closed` (see state machine) |
| `opens_at`, `deadline_at` | Nullable. Deadline is interpreted in the owner's time zone (spec Clarifications Q2) |
| `time_zone` | The owner's time zone, stored at creation for display |
| `nda_version_id` | Current NDA version (FK to `nda_versions`) |
| `watermark_template` | Default from admin settings, overridable. Placeholders `{email}`, `{group}`, `{datetime}`, `{room}` |
| `max_groups` | Copied from admin settings at creation (default 50) |
| `default_group_limit` | Participant limit for new groups (default 25) |
| `created_at`, `updated_at`, `closed_at` | |

Relationships: one room has many team members, bidder groups, NDA versions, sign-in codes, sessions, events and one optional webhook.

Validation:
- `folder_file_id` must be a folder the creator can open (FR-001) and must not be inside, or contain, another room's folder (FR-002). Checked in `RoomService` before insert, with a unique index as the last guard.
- Creation is allowed only for accounts in the groups set by the instance admin (FR-006).
- `opens_at` < `deadline_at` when both are set.

### Room team member (`data_rooms_team_members`)

| Field | Notes |
|---|---|
| `room_id`, `uid` | Unique together |
| `role` | `owner` (exactly one per room), `admin`, `editor`, `viewer` |
| `added_by`, `added_at` | |

Permissions by role (see the permission matrix in PRD section 11, referenced by the spec):
- `owner`, `admin`: all room management, grants, bidder groups, participants, webhook, activity, index downloads, preview as group.
- `editor`: folder order and document order changes, index downloads, activity view.
- `viewer`: activity view and index downloads only.

Validation: the owner can hand ownership to an admin (FR-004); the owner cannot be removed without a handover.

### NDA version (`data_rooms_nda_versions`)

| Field | Notes |
|---|---|
| `id`, `room_id` | |
| `version` | Monotonic integer per room |
| `text` | Plain text, from the deal team |
| `created_by`, `created_at` | |

Changing the NDA text creates a new version. Visitors must accept the current version before reading (FR-015).

### Bidder group (`data_rooms_groups`)

| Field | Notes |
|---|---|
| `id`, `room_id` | |
| `name` | May duplicate another group's name in the same room (spec edge case). Shown to the deal team with `id` |
| `participant_limit` | Default 25 from admin settings (FR-021) |
| `created_by`, `created_at`, `deleted_at` | Soft-deleted groups are removed from visitor sessions at once |

Limits: up to `max_groups` groups per room (FR-007).

### Grant (`data_rooms_grants`)

| Field | Notes |
|---|---|
| `id`, `room_id`, `group_id` | Unique (`group_id`, `node_file_id`) |
| `node_file_id` | Folder or document in the room |
| `level` | `view` or `download` (FR-008) |
| `created_by`, `created_at`, `updated_at` | |

Effective-grant rule (FR-009, R3): the nearest grant on the node or an ancestor inside the room. A grant on a folder applies to its subfolders and documents. A grant on a subfolder overrides a grant on its parent for that group only.

Lifecycle: grants for a removed node are deleted (spec edge case "folder or document removed"). Grants are keyed by file ID, so a moved or renamed folder keeps its grant (spec edge case).

### Participant (`data_rooms_participants`)

| Field | Notes |
|---|---|
| `id`, `room_id`, `group_id` | |
| `email` | Lower-case. Unique (`room_id`, `email`). The same address in two rooms is two participants (spec Assumptions) |
| `role` | `lead` or `member` |
| `invited_by` | Visitor id or deal-team uid. Shown to admins (FR-020) |
| `invited_at`, `nda_accepted_version_id`, `nda_accepted_at` | Acceptance is per current version (FR-015) |
| `removed_at` | Soft removal; removal ends sessions at once (FR-016) |

Rules:
- A lead can invite, promote, demote and remove only within their own group (FR-018). Members cannot do any of these (FR-022).
- Group participant count is checked before insert (FR-021); the refusal message is clear (spec US3 scenario 5).
- An internal account with the same address keeps its internal rights and gets only visitor rights in the room (spec edge case).

### Sign-in code (`data_rooms_sign_in_codes`)

| Field | Notes |
|---|---|
| `id`, `room_id`, `participant_id` | |
| `code_hash` | Hash of the six-digit code (R4) |
| `expires_at` | Created time + 10 minutes (FR-012) |
| `used_at` | Set on success; a used code is refused (spec edge case) |
| `wrong_attempts` | Reset on success or on a new code |
| `locked_until` | Set after 5 wrong codes, to now + 15 minutes (FR-013) |
| `created_at` | |

Lock state is per participant, so it does not affect other addresses (spec edge case).

### Visitor session (`data_rooms_sessions`)

| Field | Notes |
|---|---|
| `id`, `room_id`, `participant_id` | |
| `token_hash` | Hash of the cookie value |
| `expires_at` | Created time + 12 hours (FR-016) |
| `revoked_at` | Set on removal, group removal, room closure, or deal-team sign-out |
| `created_at`, `last_seen_at` | |

Revocation is checked on every visitor request (FR-016, spec edge case "removed while reading"). The closure job also revokes all open sessions (FR-037).

### Room event (`data_rooms_events`)

| Field | Notes |
|---|---|
| `id`, `room_id`, `group_id`, `participant_id` | Participant is nullable for deal-team events |
| `type` | `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed`, plus deal-team events recorded for audit: `grant.changed`, `participant.invited`, `participant.removed` (where useful for the Activity view) |
| `node_file_id` | Nullable. Index number is derived from the tree at event time and stored as text for stability (`index_path`) |
| `page_from`, `page_to`, `duration_seconds` | For `document.viewed`. Duration is accumulated from client heartbeats, capped per heartbeat |
| `ip`, `created_at` | |

Visibility: deal-team roles only (FR-030, FR-031). Events are written in the same transaction as the action they record when possible.

### Webhook (`data_rooms_webhooks`)

| Field | Notes |
|---|---|
| `room_id` | Unique: one webhook per room (FR-032) |
| `url` | `http` or `https` only |
| `secret_encrypted` | Nullable, stored with `ICrypto` |
| `enabled` | |
| `updated_by`, `updated_at` | URL changes are audited (FR-036, FR-040) |

### Webhook delivery (`data_rooms_webhook_deliveries`)

| Field | Notes |
|---|---|
| `id`, `room_id`, `event_id` | |
| `attempt`, `next_attempt_at` | Retry schedule 5, 15, 30 minutes (R9) |
| `status` | `pending`, `delivered`, `failed` |
| `http_status`, `response_excerpt` | Excerpt is capped; shown to admins (FR-035) |
| `created_at`, `updated_at` | |

## Derived data (not stored)

### Room index

Computed by `IndexService` from the tree under `folder_file_id`:
- Index number: the 1-based position among siblings, joined with dots from the room root. Folders and documents share the same numbering scheme.
- Path: the room-relative path of each item.
- Visitor view: the same numbers, filtered through `AccessResolver` (R8).

Cached files (PDF or XLSX) are stored in `IAppData` and keyed by a hash of the rendered rows, so a change to contents or order produces a new file.

## State machines

### Room

```text
draft ──(opens_at reached, or manual open)──▶ open
open  ──(deadline_at reached, or manual close)──▶ closed
closed ──(admin reopens)──▶ open
draft, open, closed ──(admin deletes)──▶ removed (rows deleted, folder untouched, FR-005)
```

Rules:
- Visitors can see a room only in `open` state (FR-003, US6 scenario 1).
- On transition to `closed`: revoke all sessions, write `room.closed` event, send the `room.closed` webhook event, record audit entry (FR-040). Access denial is also checked on each request against `deadline_at`, so denial starts at the deadline, not at the next job run (FR-037).
- A download in progress when the deadline passes completes; no new request succeeds (spec edge case).

### Participant

```text
invited ──(valid code, first sign-in)──▶ active
invited/active ──(removed by admin or lead)──▶ removed
active ──(NDA version changes)──▶ active, but nda_accepted_version_id is stale and must be re-accepted before reading
```

### Sign-in code

```text
issued ──(valid, unexpired, unused)──▶ used
issued ──(expires_at passed)──▶ expired (refused, new code can be requested)
issued ──(5th wrong attempt for the participant)──▶ locked until locked_until
```

## Validation summary (from requirements)

| Rule | Where enforced |
|---|---|
| Folder in at most one room; no room inside a room | `RoomService` + unique index on `folder_file_id` |
| Creation limited to allowed groups | `RoomService` with admin settings, before insert |
| Grants on documents or folders only in the room tree | `GrantController` / `RoomService`: node must resolve under the folder |
| Lead scope limited to own group | `TeamService` check before every change |
| Participant limit | `TeamService` before insert |
| Code expiry, single use, lockout | `SignInCodeService` |
| Session expiry and revocation | `VisitorSessionService`, on each request |
| NDA acceptance before reading | `NdaService` check in the visitor controller chain |
| View grants never return bytes | `VisitorDownloadController` and route coverage test (plan, contracts) |
| Webhook scheme and secret handling | `WebhookService` |
