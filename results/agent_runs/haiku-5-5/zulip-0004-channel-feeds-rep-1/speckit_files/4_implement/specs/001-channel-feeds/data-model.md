# Data Model: Channel Feeds

**Feature**: `001-channel-feeds` | **Date**: 2026-12-24 | **Inputs**: [spec.md](spec.md), [research.md](research.md)

Models live in `zerver/models/` (one module per concept, following the existing layout). Field names below are the planned Django names; the spec's terms are given in parentheses.

## Entities

### ChannelFeed (Channel feed)

One feed address posting into one channel topic. Owned by exactly one realm.

| Field | Type | Notes |
|-------|------|-------|
| `id` | auto | |
| `realm` | FK `Realm` | Organization ownership (spec: "belongs to exactly one organization"). |
| `name` | `CharField(max_length=100)` | Defaults to feed title (FR-3). |
| `url` | `URLField(max_length=2048)` | Updated on permanent redirect (FR-11). Only `http`/`https` (FR-1). |
| `stream` | FK `Stream` | Target channel; may be private or web-public. |
| `topic_template` | `CharField(max_length=60)` | May contain `{feed}` and `{author}` (FR-4). |
| `interval_minutes` | `PositiveSmallIntegerField` with choices 5, 15, 30, 60 | Default 15 (FR-3). |
| `is_paused` | `BooleanField(default=False)` | |
| `auth_type` | `PositiveSmallIntegerField` choices none, basic, header_token | Default none. |
| `encrypted_credentials` | `BinaryField(null=True)` | SecretBox ciphertext; never serialized (FR-27, FR-28). |
| `needs_secret` | `BooleanField(default=False)` | Set on import of an authenticated feed (FR-41). |
| `on_company_network` | `BooleanField(default=False)` | Set only by owners/administrators (FR-23). |
| `creator` | FK `UserProfile`, `on_delete=SET_NULL`, null | Kept for display after deactivation (FR-17). |
| `created_date` | `DateTimeField(auto_now_add=True)` | |
| `last_fetch_at` | `DateTimeField(null=True)` | |
| `next_fetch_at` | `DateTimeField(null=True, db_index=True)` | Scheduler selector; null while paused. |
| `last_fetch_result` | `CharField(max_length=20)` | `success`, `not_modified`, `failed`, `paused`. |
| `last_fetch_error` | `TextField(blank=True)` | Short status for the panel (HTTP status or connection error). |
| `consecutive_failure_count` | `PositiveIntegerField(default=0)` | Reset on success (US6-4). |
| `first_failure_at` | `DateTimeField(null=True)` | Start of the current failure streak; drives the 7-day pause (FR-15). |
| `failure_notice_message` | FK `Message`, null | The single open notice; cleared on success (FR-14). |
| `http_etag` | `CharField(max_length=512, blank=True)` | Validator from last response (FR-10). |
| `http_last_modified` | `CharField(max_length=128, blank=True)` | Validator from last response (FR-10). |

**Constraints and indexes**

- No uniqueness on `(stream, topic_template, url)`: two feeds may legitimately post the same item into their own topics (spec edge case "Two feeds that publish the same item").
- Index `(realm, stream)` for the channel's feeds panel (FR-21).
- Index `next_fetch_at` (partial, `is_paused=False`) for the scheduler.

**Validation rules**

- `url` must parse as `http`/`https` with a host; checked on create, update and on each redirect.
- `interval_minutes` must be one of 5, 15, 30, 60 (FR-3).
- `topic_template` placeholders limited to `{feed}` and `{author}`; `{category}` is out of scope (spec assumptions).
- `auth_type != none` requires `encrypted_credentials` set, or the save is refused when the credential key is unset (FR-30).
- `on_company_network` may be set or cleared only by owners/administrators (FR-23); enforced in the action layer, not only in the API view.

**State transitions**

```text
active --pause (creator | admin | channel subscriber)--> paused
paused --resume--> active
active --3 consecutive failures--> active (notice posted)
active --7 days of failure streak--> paused (notice edited)
any --delete (creator | admin | channel subscriber)--> removed (messages stay; FR-18)
```

Channel archived: feed is skipped by the scheduler while the stream is archived; it resumes automatically when unarchived (spec edge case).

### ChannelFeedItem (Feed item record)

One remembered item for one feed (spec: "Feed item record").

| Field | Type | Notes |
|-------|------|-------|
| `id` | auto | |
| `channel_feed` | FK `ChannelFeed`, `on_delete=CASCADE` | |
| `item_key_hash` | `CharField(max_length=64)` | SHA-256 hex of guid/id, else link (FR-2). |
| `message` | FK `Message`, null, `on_delete=SET_NULL` | Null when the item was seen but not posted (older items, or the "and N more" overflow). |
| `first_seen_at` | `DateTimeField(auto_now_add=True)` | |

**Constraints**

- `UniqueConstraint(fields=["channel_feed", "item_key_hash"])`: this is the no-repost guarantee (FR-18). A second insert of the same key fails, and the fetch treats it as already seen.

**Rules**

- Items without any identifier are not posted and count as failed items in status (spec edge case); they have no row.
- Moderator-deleted messages leave `message` null via `SET_NULL`, so the item stays "seen" and is not reposted (spec edge case).

### FeedLinkSecret (Feed link secret)

| Field | Type | Notes |
|-------|------|-------|
| `user_profile` | `OneToOneField UserProfile`, primary key | One per user. |
| `secret` | `BinaryField(max_length=32)` | 32 random bytes; replaced on reset (FR-35). |
| `created_date` | `DateTimeField(auto_now_add=True)` | |

**Rules**

- Created on first request to copy a feed link, not at account creation, so the table stays small.
- Reset deletes and recreates the row, invalidating all links signed with the old secret (FR-33, FR-35).
- Deactivated users are refused at request time, regardless of this row (FR-33).

### Realm settings additions

Added to `Realm` in `zerver/models/realms.py`:

| Field | Type | Notes |
|-------|------|-------|
| `can_add_feeds_group` | `ForeignKey UserGroup` (`GroupPermissionSetting`) | Default members; `allow_everyone_group=False`; guests excluded by default (FR-9). |

The corresponding `RealmAuditLog` event types are listed in [research.md](research.md) Decision 12.

### Feed bot

Not a new table: a system `UserProfile` created per realm, email from `settings.FEED_BOT` (research Decision 8).

## Relationships

```text
Realm 1 --- * ChannelFeed * --- 1 Stream
ChannelFeed * --- 0..1 UserProfile (creator, SET_NULL)
ChannelFeed 1 --- * ChannelFeedItem * --- 0..1 Message
UserProfile 1 --- 0..1 FeedLinkSecret
```

## Access rules (summary, from the spec)

| Action | Allowed for |
|--------|-------------|
| Preview and add a feed | Users in `can_add_feeds_group` (FR-9) |
| Edit, pause, resume, delete | Creator, owners/administrators, subscribers to the feed's channel (FR-19) |
| Set or clear `on_company_network` | Owners and administrators only (FR-23) |
| List a channel's feeds | Users who can access the channel; administrators see all feeds (US8) |
| Export OPML | Owners and administrators (FR-39) |
| Import OPML | Owners and administrators (FR-40) |
| Copy feed link | Users who can open the view (FR-31) |

## Migration notes

- Three migrations as described in research Decision 10. The `ChannelFeed` and `ChannelFeedItem` tables are new, so they cannot break the previous release's code.
- `Message` gets no new columns.
- The `FEED_BOT` system user is created by a backfill helper, not in DDL.
