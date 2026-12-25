# Data Model: Data Rooms

All tables use the `dataroom_` prefix (Oracle-safe names ≤ 27 chars). Internal ids are bigint autoincrement and **never leave the deal-team API surface**; visitor-facing identifiers are random tokens or HMAC handles (research R-4). Timestamps are UTC unix integers.

## dataroom_rooms — Data room
| Field | Notes |
|---|---|
| id, token (unique, random 32 chars) | token is the public address segment |
| folder_file_id (unique) | enforces FR-003; plus service check for ancestor/descendant overlap using file paths/ids |
| access_uid | user whose folder view is used to read files (owner of record) |
| owner_uid | room owner |
| name, state (`draft`/`open`/`closed`) | |
| open_at (nullable), deadline (nullable), timezone | explicit IANA zone (FR, edge case) |
| nda_text, nda_version (int, starts 1) | version bumps on text change |
| watermark_template | default from admin config |
| language (nullable) | room email language |
| webhook_url, webhook_secret (ICrypto, nullable) | one webhook per room |
| created_at, opened_at, closed_at, first_visitor_page_ms (nullable) | metrics inputs (FR-050) |

State transitions: draft→open (manual or `open_at`); open→closed (manual or deadline, evaluated on request); closed→open (reopen by admin; sessions already ended, NDA acceptance retained if version unchanged); any→deleted.

## dataroom_team — Deal-team member
room_id, uid, role (`admin`/`editor`/`viewer`); unique (room_id, uid). Exactly the owner is also an admin. Roles never add file access (FR-006).

## dataroom_groups — Bidder group
id, room_id, public_id (random), name (≤128), participant_limit (nullable → default). Unique (room_id, name). Limit of groups per room enforced in service.

## dataroom_grants — Grant
id, group_id, folder_file_id, level (`view`/`download`); unique (group_id, folder_file_id). Effective level for a node = grant on nearest ancestor-or-self folder with a grant for the group; none → not visible. Rows removed when the folder is deleted or leaves the room.

## dataroom_participants — Participant
id, room_id, group_id, public_id (random), email (lowercased), email_hash (HMAC, for lookups/throttling), role (`lead`/`member`), invited_by_type (`team`/`participant`), invited_by_ref, invitation_sent_at, invitation_held (bool, Draft), created_at. Unique (room_id, email_hash) → FR-021. Group must keep ≥1 lead (service rule).

## dataroom_codes — Sign-in code
key_hash (HMAC of room+email; exists for invited and non-invited addresses alike), participant_id (nullable), code_hash, expires_at, used_at, failed_attempts, paused_until, issued_at. Only the newest unused code per key is valid.

## dataroom_sessions — Visitor session
id (random 256-bit, stored hashed), room_id, participant_id, created_at, expires_at (≤12 h), last_seen. Deleted on removal, close, deletion.

## dataroom_nda — NDA acceptance
room_id, participant_id, nda_version, accepted_at, email (snapshot). Unique (participant_id, nda_version).

## dataroom_events — Room event
id, room_id, participant_id, group_id, type (`visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed`), file_id, index_number (snapshot), pages_viewed, seconds_spent, first_page_ms, created_at. Append-only; removed with the room. Never written for previews.

## dataroom_index_order — Sibling ordering
room_id, parent_file_id, file_id, position; unique (room_id, file_id). Index numbers are computed, not stored.

## dataroom_deliveries — Webhook delivery
id, room_id, event_type, payload (JSON), attempt (0–3), next_attempt_at, status (`pending`/`delivered`/`failed`), last_http_status, last_error (truncated), created_at.

## Validation rules (summary)
- Group name and emails validated (`IEmailValidator`); lowercase-normalised.
- Participant count per group ≤ limit; groups per room ≤ limit (FR-010, FR-025).
- Watermark template: only `{email} {group} {datetime} {room}`; unknown placeholders rejected at save; identity always appended at render.
- Webhook URL: http/https only, SSRF-checked on save/test and every delivery.
- Deadline > open_at; timezone valid.

## Relationships
Room 1—* Team, Group, Participant, Event, Delivery; Group 1—* Grant, Participant; Participant 1—* Session, NDA, Event.
