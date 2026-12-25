# Data Model: Embedded Conversations

Migrations follow the `discourse-migration` skill (additive, nullable or defaulted columns; indexes created concurrently where required).

## embeddable_hosts (existing, extended)

| Column | Type | Notes |
|--------|------|-------|
| `team_group_id` | integer, null, FK `groups` (on delete set null), indexed | Zero or one team. Validation: not an automatic group, not a self-join group (`public_admission`/`allow_membership_requests` open or `public_admission: true`). A group may serve many hosts. |
| `commenting_enabled` | boolean, not null, default false | Off for every host until a team member/admin turns it on (FR-037). Cannot be turned on without a current key. |
| `sign_in_url` | string(1000), null | http(s) only, validated. |
| `feed_url` | string(1000), null | http(s) only; hostname must equal the host's domain (case-insensitive, same port rules). |
| `intranet` | boolean, not null, default false | Admin-only changes. |
| `last_feed_checked_at` | datetime, null | Used for due-ness; the detail lives in `embeddable_host_feed_checks`. |

Existing: `host`, `allowed_paths`, `category_id`, `user_id`, `class_name`.

Relationships: `belongs_to :team_group, class_name: "Group", optional: true`; `has_many :keys, class_name: "EmbeddableHostKey", dependent: :destroy`; `has_many :reader_links, class_name: "EmbedReaderLink", dependent: :destroy`; `has_one :feed_check`; `has_many :topic_embeds` (nullify).

## embeddable_host_keys (new)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint pk | |
| `embeddable_host_id` | integer, not null, FK, indexed | |
| `status` | integer enum: `current`, `previous` | At most one `current` per host (partial unique index where status=current). Retired keys are deleted. |
| `encrypted_secret` | text, not null | `MessageEncryptor` ciphertext (research R2). Excluded from every serializer, `inspect` and filtered params. |
| `secret_fingerprint` | string(8), not null | First 8 hex of SHA-256, shown on the host page so teams can tell which key is live; not sufficient to recover the secret. |
| `retire_at` | datetime, null | Set on rotation: now + 1 hour. |
| `created_at`, `updated_at` | datetime | |

State transitions: none → `current` (generate); `current` → `previous` + new `current` (rotate; any older `previous` is deleted immediately); `previous` → deleted (after `retire_at` via sweep or verification-time check, or immediate retire by a team member).

## embed_reader_links (new)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint pk | |
| `embeddable_host_id` | integer, not null, FK (cascade) | |
| `reader_id` | string(255), not null | Host-site reader id (`sub`). |
| `user_id` | integer, not null, FK users (cascade) | Stale links disappear with the user. |
| `last_avatar_url` | string(1000), null | To detect avatar URL changes (FR-006). |
| `last_seen_at` | datetime, not null | Feeds "readers signed in" reporting. |
| `created_at`, `updated_at` | datetime | |

Indexes: unique (`embeddable_host_id`, `reader_id`); (`user_id`).

## embeddable_host_feed_checks (new)

One row per host (unique `embeddable_host_id`): `checked_at`, `http_status` (integer, null), `entry_count` (integer), `new_entry_count`, `error` (string, null), `response_excerpt` (string, max 2,000 chars, truncated on write). Visible only to team and admins; sanitized on render.

## topic_embeds (existing, extended)

`embeddable_host_id` integer, null, FK (on delete set null), indexed. Set on import; lazily backfilled. Used for host-scoped moderation and reporting.

## Reporting events

- Comments per article / active commenters (30 days): derived from reply `posts` joined through `topic_embeds` (no new storage); every non-first post on a host article counts.
- Readers signed in: count of `embed_reader_links.last_seen_at` in the period.
- "Continued on forum": `embed_handoff_events`-style counter stored in Redis hash per host/day (`embed_handoffs:<host_id>:<yyyymmdd>`), retained 90 days. No new table.

## Site settings (area `embedding`, admin-only)

`embed_conversations_enabled` (bool, default false), `embed_reader_token_max_age_hours` (int, default 24, min 1, max 168), `embed_feed_poll_minutes` (int, default 15, min 5), `embed_comment_box_min_trust_level` (enum 0..4, default 0).

## Staff action log (UserHistory) types

`embed_host_team_changed`, `embed_host_key_rotated`, `embed_host_key_retired`, `embed_host_settings_changed` (changed field names only), `embed_commenters_downloaded` (host, period). None include key material.

## Validation summary

- Host URLs (`sign_in_url`, `feed_url`): scheme in `http|https`, valid host, no credentials; feed host equals host domain.
- `team_group_id`: see above; changing it is admin-only.
- Category: team members may only choose categories where `guardian.can_create_topic_on_category?` is true for them; admins unrestricted.
- Comment: PostCreator validations and site limits unchanged.
