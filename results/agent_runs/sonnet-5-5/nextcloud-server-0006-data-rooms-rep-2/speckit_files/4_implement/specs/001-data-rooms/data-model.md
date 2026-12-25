# Data Model: Data Rooms

Tables are created in one migration under `apps/dataroom/lib/Migration/`. Prefix `dataroom_`. All ids are bigint autoincrement unless noted; timestamps are UTC integers. Visitor-facing ids are opaque (see research R4).

| Table | Key columns | Notes |
|---|---|---|
| `dataroom_rooms` | id, `uuid` (public room id), name, `folder_file_id` (unique), `owner_uid`, `state` (draft/open/closed), `opens_at`, `deadline`, `timezone`, `nda_text`, `nda_version`, `watermark_template`, `item_secret` (per-room HMAC key, encrypted), `webhook_url`, `webhook_secret` (encrypted), `index_version`, `created_at` | `folder_file_id` unique enforces FR-002 (subtree overlap checked in `RoomService`) |
| `dataroom_team_members` | id, room_id, uid, `role` (admin/editor/viewer) | unique (room_id, uid); ≥1 admin always |
| `dataroom_groups` | id, room_id, name | max 50 per room (setting) ; unique (room_id, lower(name)) |
| `dataroom_grants` | id, group_id, `folder_file_id`, `level` (view/download) | unique (group_id, folder_file_id); no row = no access |
| `dataroom_participants` | id, room_id, group_id, `email` (normalised), `role` (lead/member), `invited_by_type` (team/lead), `invited_by` , `created_at`, `removed_at` null | unique (room_id, email) → one group per room; ≤25 per group; ≥1 lead per group |
| `dataroom_codes` | id, room_id, email, `code_hash`, `expires_at`, `attempts`, `used_at` | purged after expiry |
| `dataroom_lockouts` | room_id, email, `locked_until`, `failures` | 5 failures → 15 min |
| `dataroom_sessions` | id, `token_hash`, participant_id, `expires_at`, `created_at`, `csrf_hash` | 12 h; checked live per request |
| `dataroom_nda` | id, participant_id, `nda_version`, `accepted_at`, email | latest version required |
| `dataroom_events` | id, room_id, group_id, participant_id, `type` (sign_in, nda, view, download, closed), file_id, `index_number`, `pages`, `seconds`, `created_at` | deal-team only; CSV source |
| `dataroom_index_entries` | id, room_id, `file_id`, `parent_file_id`, `position` | numbers derived |
| `dataroom_webhook_deliveries` | id, room_id, event_type, payload, `attempt`, `next_attempt_at`, `status`, `http_status` | max 3 retries over 30 min |

## Relationships and rules
- Room 1—N groups, team members, participants, events; group 1—N grants, participants.
- Grant inheritance: effective grant = nearest ancestor grant in the room subtree for that group.
- Participant removal sets `removed_at` and deletes sessions in the same transaction; group deletion cascades participants, grants and sessions; room deletion cascades everything, leaving files untouched.
- Emails: trim + lowercase before every lookup/insert; at most one participant per (room, email).

## State transitions
- Room: Draft → Open (manual/at `opens_at`); Open → Closed (manual/at `deadline`, ≤5 min); Closed → Open (admin reopen, participants stay). Draft ↛ Closed except by delete.
- Code: issued → used | expired | locked-out.
- Session: active → expired (12 h) | revoked (removal, group delete, room closed/deleted).
