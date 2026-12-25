# Data Model: Embedded Conversations

**Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Migrations are made with the repository's generators. All are pre-deploy and additive. Indexes on existing tables are created concurrently. No migration writes rows.

## Changed tables

### `embeddable_hosts`

| Column | Type | Rules |
|---|---|---|
| `team_group_id` | integer, null | One team at most. Not automatic and not `public_admission` when set (FR-034). Set by admins only. |
| `commenting_enabled` | boolean, default false, not null | |
| `sign_in_url` | string(2000), null | `http` or `https`, no credentials |
| `feed_url` | string(2000), null | Same rule. Changing it clears the last feed result. |
| `intranet` | boolean, default false, not null | Admins only, and only when the operator permits it |
| `session_epoch` | integer, default 0, not null | Raised on immediate revocation and on team change |
| `account_limit_reached_at` | datetime, null | Shown to admins (FR-015) |

Index: `team_group_id`. Existing columns and `category_id` keep their meaning.

### `topic_embeds`

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id` | integer, null | Owner of the article. Null means no host has rights over it ([R3](./research.md#r3-deciding-which-host-an-article-belongs-to)). |
| `source_digest` | string(64), null | Last feed entry imported |

Indexes: `(embeddable_host_id, topic_id)`, and `topic_id`, which has no index today.

## New tables

### `embeddable_host_keys`: sign-in keys

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id` | bigint, not null | |
| `encrypted_secret` | text, not null | Never serialised or logged |
| `created_by_id` | bigint, null | |
| `expires_at` | datetime, null | Null for the current key. Set to one hour ahead when replaced. |

Partial unique index on `embeddable_host_id` where `expires_at IS NULL`, so there is one current key. At most two rows per host.

### `embed_reader_links`: reader link

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id` | bigint, not null | |
| `reader_id` | string(255), not null | Not blank, no control characters, must not look like an email address (FR-054) |
| `user_id` | bigint, not null | |
| `origin` | integer, not null | `created_by_host: 0`, `approved_by_holder: 1` |
| `approved_at` | datetime, null | Required for `approved_by_holder` |
| `acknowledged_at` | datetime, null | When a holder who confirmed their email later reviewed the link (FR-010) |
| `avatar_url` | string(2000), null | Last avatar address seen |
| `avatar_upload_id` | bigint, null | Upload applied from the token. Later changes apply only while it is still the user's avatar (FR-012). |
| `last_seen_at`, `last_continued_at` | datetime, null | Written at most once an hour. Used for the 30-day totals. |

Unique index `(embeddable_host_id, reader_id)`. Index `user_id`.

### `embed_connection_requests`: connection approval

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id` | bigint, not null | |
| `reader_id` | string(255), not null | |
| `user_id` | bigint, not null | Account that must approve |
| `token_hash` | string(64), not null, unique | Page link |
| `email_token_hash` | string(64), null, unique | Emailed link. Replaced on each send. |
| `expires_at` | datetime, not null | One hour after creation |
| `consumed_at` | datetime, null | Set once, under a row lock |

Expired and used rows are removed daily.

### `embed_comments`: comments made through an embed

| Column | Type | Rules |
|---|---|---|
| `post_id` | bigint, not null, unique | |
| `embeddable_host_id` | bigint, not null | |

A reader may change a post in the embed only if it has a row here for the same host and its author is the linked account (FR-022).

### `embeddable_host_feed_checks`: feed check result

One row per host.

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id` | bigint, not null, unique | |
| `next_check_at` | datetime, not null, indexed | Moved forward to claim a check |
| `checked_at` | datetime, null | |
| `status` | string(30), null | See below |
| `http_status` | integer, null | |
| `entry_count`, `created_count`, `updated_count`, `ignored_count` | integer, default 0 | |
| `response_excerpt` | text, null | First 2,000 characters, valid UTF-8, shown as text |

Status values: `ok`, `more_pending` (over 100 new entries, or the time limit was reached), `timed_out`, `too_large`, `invalid_feed`, `unsupported_format`, `http_error`, `address_not_allowed`, `unreachable`.

### `embed_host_daily_stats`: daily totals

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id`, `date` | bigint, date, not null | Unique together |
| `started_count` | integer, default 0 | Page loads in which someone first used the comment box or **Sign in to comment** |

Used only to measure SC-001. No reader is identified. Published comments come from `embed_comments`.

## Not stored in the database

| Item | Where | Life |
|---|---|---|
| Reader token | Page memory only | Until its expiry |
| Embed session | Encrypted value in page memory | Until the token's expiry |
| Continue reference | Redis: topic, user and link ids | Five minutes, single use |
| Shared list HTML | `Discourse.cache`, by topic and locale | One minute, then served stale only while one process refreshes it |

## State changes

**Sign-in key**: none → current → previous (one hour) → deleted. Rotating deletes any previous key first. Immediate revocation deletes both and raises `session_epoch`.

**Reader link**: absent → active → removed. A link is *inactive*, not removed, while its user is staff or a configured developer, suspended, inactive or unapproved. Silenced users keep an active link and are refused when they comment.

**Connection request**: pending → approved, or pending → expired. Approval creates the link in the same transaction and is refused if the reader id was linked meanwhile.

**Host team**:

| Event | Keys | Sessions | Team rights | Links |
|---|---|---|---|---|
| Team set for the first time | kept | kept | begin | kept |
| Team replaced or removed, or its group deleted | deleted | ended | end | kept |
| Host deleted | deleted | ended | end | deleted, with requests, feed result, daily totals and `embed_comments` rows |
| Feature switched off | kept | refused | inactive | kept |

Accounts, topics and posts are never deleted by these events. Group deletion runs the same service as removing the team. Deleting a category already deletes its hosts, and that now follows the "Host deleted" row.

## Settings

| Setting | Default | Limits | Visible to client |
|---|---|---|---|
| `embedded_conversations_enabled` | false | | yes |
| `embedded_conversations_max_token_lifetime_hours` | 24 | 1–168 | no |
| `embedded_conversations_feed_interval_minutes` | 15 | 5–1440 | no |
| `embedded_conversations_min_trust_level` | 0 | 0–4 | no |
| `embedded_conversations_max_new_accounts_per_host_per_hour` | 5000 | 1–100000 | no |

All use `area: "embedding"`. Global setting: `allow_intranet_embeddable_hosts`, default `false`.

## Staff action log

New `UserHistory` actions, all admin-only in the log: `embeddable_host_team_change`, `embeddable_host_key_generate`, `embeddable_host_key_rotate`, `embeddable_host_key_revoke`, `embeddable_host_settings_change`, `embeddable_host_intranet_change`, `embeddable_host_commenters_export`.

Each records the acting user and `host: <hostname> (<id>)`. Setting changes list field names only, because a feed address can contain a private access key. The existing `embeddable_host_update` entry must also omit the new address values.
