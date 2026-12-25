# Data Model: Channel Feeds

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's Key Entities section. Field names are proposals for the Django models in
`zerver/models/channel_feeds.py`; they follow the naming in existing models such as `ChannelFolder`.

## ChannelFeed

One external address that posts into one channel and topic of one organization.

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK Realm, CASCADE | Denormalised for scoping and cascading deletes |
| `channel` | FK Stream, CASCADE | Target channel. Changing it does not repost items (FR-020) |
| `name` | CharField(max 100) | Default: feed title |
| `url` | URLField(max 2048) | `http` or `https` only (FR-001). Replaced on permanent redirect (FR-009) |
| `topic_name` | CharField(MAX_TOPIC_NAME_LENGTH) | May contain `{feed}` and `{author}` (FR-002). Expanded at post time |
| `interval_minutes` | PositiveSmallIntegerField | One of 5, 15, 30, 60; default 15 (FR-002) |
| `auth_type` | CharField choices | `none`, `basic`, `header_token` |
| `company_network` | BooleanField default False | Owner/admin only (FR-023). See research R-13 |
| `creator` | FK UserProfile, SET_NULL, null | Kept for display after deactivation (FR-016) |
| `paused` | BooleanField default False | |
| `pause_reason` | CharField choices, null | `user`, `channel_archived`, `failures`, `awaiting_secret` (research R-10; FR-044 for imports) |
| `next_fetch_at` | DateTimeField, indexed | Claimed by the poller (research R-5) |
| `last_fetch_at` | DateTimeField, null | |
| `last_status` | CharField(max 500) | Short status text, for example "200 OK, 2 new items" or "HTTP 500" |
| `failure_count` | PositiveIntegerField default 0 | Consecutive failures (FR-014, FR-015) |
| `failure_started_at` | DateTimeField, null | Start of the current failure run (FR-015: 7 days) |
| `failure_notice_message` | FK Message, SET_NULL, null | The single notice for the run; updated, not repeated (FR-014) |
| `etag` | CharField(max 255), null | Validator for next fetch |
| `last_modified` | CharField(max 255), null | Validator for next fetch |
| `date_created` | DateTimeField | |

**Constraints**

- Unique `(realm, channel, url, topic_name)` is **not** enforced. The spec allows several feeds for one address
  (each feed is independent, per the same-item edge case).
- Check: `auth_type = 'none'` or a matching `ChannelFeedCredential` exists before the feed is active (FR-029).

**Validation rules** (from the spec)

- Name length, topic length and `{feed}`/`{author}` only (FR-002).
- Interval in {5, 15, 30, 60} (FR-002).
- Channel must be visible to the creator (FR-005).
- Creator or admin may set `company_network` (FR-023); the API rejects other callers.

**State transitions**

```text
active --pause(user)-----------------> paused(user) --resume(user)--> active
active --channel archived------------> paused(channel_archived) --unarchive(system)--> active
active --7 consecutive days failing--> paused(failures) --resume(user)--> active
paused(channel_archived) --resume(user)--> refused while the channel is archived
```

A user pause on a feed whose channel is archived sets `pause_reason = user`, so a later unarchive does not resume
it. Unarchive clears only `channel_archived`.

## ChannelFeedItem

One item already handled for a feed (spec: Feed item record).

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `feed` | FK ChannelFeed, CASCADE | |
| `item_key_hash` | CharField(64) | SHA-256 hex of the item identifier (guid/id, else link, else title plus date) |
| `message` | FK Message, SET_NULL, null | Null for items recorded without a message ("and N more", first-fetch backlog) |
| `date_created` | DateTimeField | |

**Constraints**: unique `(feed, item_key_hash)` (FR-012, SC-003).

**Notes**

- Identity is per feed, so the same item in two feeds is posted twice by design (edge case).
- Raw external identifiers are not stored; only the hash (research: alternatives in plan.md).
- Rows for "and N more" and the first-fetch backlog are created with `message = NULL` so they are never posted later.

## ChannelFeedCredential

Secret material for a feed with authentication. Kept in its own table so that serialisers for `ChannelFeed` cannot
include it (FR-028, SC-006).

| Field | Type | Notes |
|---|---|---|
| `feed` | OneToOne ChannelFeed, CASCADE, primary key | |
| `username` | CharField(max 255), null | Basic auth username. Shown to editors (FR-028 allows the username) |
| `header_name` | CharField(max 100), null | Header name for header-token auth. Shown to editors |
| `encrypted_secret` | TextField | SecretBox output, base64. Password, token, or header value. Never returned by any API |

**Rules**

- Written only by the feed create and edit actions. Edit without a new secret keeps the stored value (edge case;
  FR-022).
- Read only by `zerver/lib/channel_feeds/credentials.py` and `fetch.py`.
- Exports and audit extra-data never include this row's secret (FR-042).

## UserProfile (existing model), new field

| Field | Type | Notes |
|---|---|---|
| `feed_link_secret` | CharField(64), default generated | 32 random bytes, hex. Regenerated by Reset (FR-036). Set for existing users in migration 0819 |

**Rules**

- Reset changes only the requesting user's value and writes an audit event (FR-047).
- Deactivation does not change it, but feed links return "not found" for inactive users (FR-034).

## Realm setting (existing model `Realm`), new field

| Field | Type | Notes |
|---|---|---|
| `can_add_feeds_group` | GroupPermissionSetting FK, default `role:members` | Who may create and preview feeds (FR-007) |

## Feed Bot (existing `UserProfile` system bot)

- Created per realm from `INTERNAL_BOTS` entry `FEED_BOT` (research R-12).
- Sender of all feed items and failure notices (FR-013).
- Subscribed to a private target channel on save (edge case).

## Relationships

```text
Realm 1 --- * ChannelFeed * --- 1 Stream (channel)
ChannelFeed 1 --- 0..1 ChannelFeedCredential
ChannelFeed 1 --- * ChannelFeedItem * --- 0..1 Message
ChannelFeed * --- 0..1 UserProfile (creator, SET_NULL)
ChannelFeed * --- 0..1 Message (failure_notice_message, SET_NULL)
UserProfile 1 --- 1 feed_link_secret (column)
```

## Indexes

- `ChannelFeed(next_fetch_at)` partial index where `paused = false`, for the poller.
- `ChannelFeed(realm_id, channel_id)` for channel settings listing (FR-021).
- `ChannelFeedItem(feed_id, item_key_hash)` unique, for identity checks.

## Migration plan (migration 0819, REVIEW-2)

1. Create `ChannelFeed`, `ChannelFeedItem`, `ChannelFeedCredential` tables (no data).
2. Add `UserProfile.feed_link_secret` with a default; then backfill existing users with random values in a
   separate `RunPython` step in the same migration, using batches, following the existing backfill pattern in
   `zerver/migrations/`.
3. Add `Realm.can_add_feeds_group` with the default group.
4. Backfill the Feed Bot for existing realms via the same helper used for other system bots. This is the step
   that needs a review of how existing realm bot creation is written in earlier migrations.

**Rollback**: Steps 1 and 3 reverse cleanly. Step 2 reverses by dropping the column. The Feed Bot rows remain if the
migration is reversed, which is acceptable because they are inert without the table.

## Audit events (RealmAuditLog)

Event types, in a new block after the channel folder block (values 901 to 905 are channel folders, 1001 is
`INVITATION_REVOKED`). Chosen values, from `zerver/models/realm_audit_logs.py`:

- `CHANNEL_FEED_CREATED` = 906. Extra data: `feed_id`.
- `CHANNEL_FEED_EDITED` = 907 (extra data lists changed fields, FR-047; never values of secrets).
- `CHANNEL_FEED_DELETED` = 908.
- `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` = 909 (Phase 5, not yet used).
- `CHANNEL_FEED_PAUSED` = 910.
- `CHANNEL_FEED_RESUMED` = 911.
- `USER_FEED_LINK_SECRET_RESET` = 912.
