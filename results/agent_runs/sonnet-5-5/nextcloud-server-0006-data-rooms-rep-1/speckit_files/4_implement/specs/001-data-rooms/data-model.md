# Data Model: Data Rooms

Tables are created by one migration (`Version1000Date20261224000000`), prefixed `dr_`. Ids are bigint autoincrement unless noted. Every table with `room_id` is deleted on room deletion (FR-005). Timestamps are UTC integers.

## dr_rooms (Room)
| Field | Notes |
|---|---|
| id | |
| file_id | root folder file id; **unique** (FR-002) |
| name | 1..255 |
| owner_uid | internal user id; only informational, access never depends on it (FR-006) |
| state | `draft` / `open` / `closed` |
| opens_at | nullable; automatic opening |
| deadline_at, deadline_tz | UTC instant + IANA zone, defaults to owner's zone |
| nda_text, nda_version | version increments when text changes |
| watermark_template | default from admin setting |
| public_token | random 32 chars used only in the visitor URL to select the room; grants nothing by itself |
| created_at | |

Rules: non-nested rooms (no ancestor or descendant folder is a room root) checked at creation and on node moves; state transitions: draft→open, open→closed, closed→open (admin only), any→deleted.

## dr_team (Deal-team member)
`room_id`, `uid`, `role` (`admin`/`editor`/`viewer`); unique (room_id, uid). The owner is always an admin. Roles grant no file permission (FR-004); file operations still use the caller's Files permissions.

## dr_groups (Bidder group)
`id`, `room_id`, `name`, `max_participants` (default from settings), `created_at`. Count per room capped (default 50). Name unique per room.

## dr_grants (Grant)
`room_id`, `group_id`, `file_id` (folder), `level` (`view`/`download`); unique (group_id, file_id). Effective level per node: nearest ancestor grant up to the room root; none means invisible.

## dr_participants (Participant)
| Field | Notes |
|---|---|
| id | |
| room_id, group_id | |
| email_hash | SHA-256 of lowercased email, **unique with room_id** (FR-021) |
| email | stored for display, watermark, activity |
| role | `lead` / `member` |
| invited_by_type, invited_by_ref | `team` + uid, or `participant` + id |
| status | `active`, `removed` |
| created_at | |

Rules: a lead can only create rows with its own `group_id` (derived server-side); at least one lead remains after lead-made changes; limit per group enforced inside a transaction.

## dr_codes (Sign-in code)
`id`, `room_id`, `email_hash`, `code_hash` (`IHasher`), `expires_at`, `used_at`, `created_at`. Wrong-attempt state lives in `dr_attempts`: `room_id`, `email_hash`, `failures`, `locked_until`.

## dr_sessions (Visitor session)
`id`, `token_hash` (SHA-256), `participant_id`, `room_id`, `created_at`, `expires_at` (≤12 h), `last_seen`, `is_preview` (never true for visitors; preview uses a separate Nextcloud-user path and creates no row).

## dr_nda_acceptances
`participant_id`, `room_id`, `nda_version`, `email`, `accepted_at`.

## dr_events (Room event)
`id`, `room_id`, `participant_id`, `group_id`, `type` (`signed_in`, `nda_accepted`, `viewed`, `downloaded`, `room_closed`, `signin_locked`), `file_id`, `index_number` (room-wide), `pages`, `duration_seconds`, `created_at`. Preview as bidder group writes nothing.

## dr_webhooks
`room_id` (unique), `url`, `secret_encrypted` (nullable, write-only), `updated_at`.

## dr_webhook_deliveries
`id`, `room_id`, `event_type`, `payload`, `attempt`, `next_attempt_at`, `status` (`pending`, `delivered`, `failed`), `last_http_status`, `last_error`, `created_at`.

## dr_index (Index entry order)
`room_id`, `file_id`, `parent_file_id`, `position`; unique (room_id, file_id). Defaults to name order for items not yet ordered. Numbers are derived: room-wide number = path of positions among all items; the group-visible number is computed over only the items the group may see so gaps reveal nothing.

## Relationships
Room 1—n Group, Team, Grant, Participant, Event; Group 1—n Participant, Grant; Participant 1—n Session, Acceptance, Event; Room 1—0..1 Webhook.
