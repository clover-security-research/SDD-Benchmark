# Data Model: Embedded Conversations

## EmbeddableHost (existing table `embeddable_hosts`, additive columns)

| Column | Type | Notes |
|---|---|---|
| team_group_id | integer, null, FK `groups` on delete nullify, indexed | Host team. Admin-only to change. |
| commenting_enabled | boolean, not null, default false | FR-033: off until a team or admin enables it. |
| sign_in_url | string, null | Must be `https` (or http for localhost). |
| feed_url | string, null | Must belong to the host's domain (FR-027). |
| intranet | boolean, not null, default false | Admin-only (FR-019). |
| reader_public_key | text, null | PEM public key. The private key is never stored. |
| previous_reader_public_key | text, null | Valid until `previous_reader_key_expires_at`. |
| previous_reader_key_expires_at | datetime, null | Set to rotation time plus 1 hour. |
| reader_key_rotated_at | datetime, null | Shown on the host page, safe to display. |
| feed_checked_at | datetime, null | Feed status (FR-025). |
| feed_status | string, null | HTTP status or error code, such as `200`, `ssrf_refused`, `too_large`, `parse_error`. |
| feed_entry_count | integer, null | |
| feed_response_excerpt | string, null, max 2000 | Plain text, escaped at render. |

Validations: `sign_in_url` and `feed_url` are valid URIs. `feed_url` host equals `host` (ignoring port). `category_id` must be creatable by the team when set by a non-admin. Associations: `belongs_to :team_group, class_name: "Group", optional: true`, `has_many :readers, class_name: "EmbeddableHostReader"`.

State: key lifecycle is `no key` to `generate` (current set) to `rotate` (current becomes previous for 1 hour, new current). Verification tries current, then previous while unexpired.

## EmbeddableHostReader (new table `embeddable_host_readers`)

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| embeddable_host_id | integer, not null, FK, `on_delete: cascade` | |
| host_reader_id | string, not null, max 255 | The token's `sub`. |
| user_id | integer, not null, FK `users`, `on_delete: cascade` | |
| avatar_url | string, null | Last applied avatar address, for change detection. |
| last_seen_at | datetime | Updated at most once an hour. |
| last_continued_at | datetime, null | Set on "Open full discussion". |
| created_at, updated_at | datetime | |

Indexes: unique (`embeddable_host_id`, `host_reader_id`). Index on `user_id`. Rule: the link by host and reader id wins over a changed email. Multiple links to one user are allowed.

## CategoryModerationGroup (existing, additive)

| Column | Type | Notes |
|---|---|---|
| managed_by_embedding | boolean, not null, default false | Rows created by `EmbeddableHost::SyncModeration`. Only marked rows are ever deleted by sync. |

## Derived and transient (no table)

- **Reader token**: claims described in [contracts/reader-token.md](contracts/reader-token.md). Verified on each request and never persisted.
- **Embed session**: a verified token plus a resolved `EmbeddableHostReader`, valid until `exp`.
- **Embedded article topic**: `Topic` with a `TopicEmbed`, in the host's category.
- **Commenter**: a `User` with replies (post number above 1) in the host's embedded topics, aggregated per query.
- **Audience**: `public`, `none`, or a digest of readable group ids, used for cache keys.

## UserHistory actions (existing enum, new values)

`embeddable_host_team_change`, `embeddable_host_key_rotate`, `embeddable_host_commenters_export`. Use the next free integer ids. Key values are never logged.

## Site settings

`embed_conversations_enabled`, `embed_reader_token_max_lifetime_hours`, `embed_feed_poll_interval_minutes`, `embed_comment_box_min_trust_level`.
