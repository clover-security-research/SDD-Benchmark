# Data Model: Channel Feeds

**Feature**: `001-channel-feeds` | **Research**: [research.md](research.md)

New Django models go in `zerver/models/channel_feeds.py`. Each table is scoped
to a realm, as the other realm-scoped models are. Field types follow the
existing conventions in `zerver/models/` (for example `CharField` with explicit
`max_length`, `TextChoices`-style integer enums, `SET_NULL` for optional
references).

## ChannelFeed

One feed in one organization. Source: spec "Channel Feed".

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK `Realm` | Scope of every query. |
| `name` | CharField | Defaults to the feed title on save. |
| `url` | URLField, max 2048 | The current address. Updated on a permanent redirect (FR-010). |
| `stream` | FK `Stream` | Destination channel. Archiving a channel sets `deactivated`, so the FK stays valid. |
| `topic_template` | CharField, max `MAX_TOPIC_NAME_LENGTH` | Defaults to the feed title. May contain `{feed}` and `{author}` (FR-003). |
| `interval_minutes` | smallint | One of 5, 15, 30, 60. Default 15 (FR-002). Validated in the action layer and by a `CheckConstraint`. |
| `auth_type` | smallint enum | `NONE`, `BASIC`, `HEADER_TOKEN`. |
| `on_company_network` | bool | Default false. Only owners and administrators set it (FR-025). |
| `is_paused` | bool | Default false. |
| `paused_reason` | smallint enum, nullable | `MANUAL`, `FAILURES` (seven days, FR-015), `NEEDS_CREDENTIALS` (import, FR-043), `CHANNEL_UNAVAILABLE` (R14). Null when not paused. |
| `creator` | FK `UserProfile`, `SET_NULL`, nullable | Kept for display (FR-020). Deactivated users keep their row. |
| `notice_message_id` | FK `Message`, `SET_NULL`, nullable | The one notice that is edited, not repeated (FR-014, R13). |
| `last_fetched_at` | datetime, nullable | |
| `next_fetch_at` | datetime, indexed | Used by the scheduler (R1). Null when paused. |
| `consecutive_failure_count` | int, default 0 | Reset by any successful fetch, including a 304 "not modified" response, which posts nothing (spec Edge Cases). |
| `first_failure_at` | datetime, nullable | Starts the seven-day window (FR-015). Cleared on success. |
| `last_status` | CharField, max 500 | Human-readable result of the last fetch (HTTP status or connection error). Shown in the panel (FR-021). |
| `etag` | CharField, max 512, nullable | Validator from the last response (FR-009). |
| `last_modified` | CharField, max 64, nullable | Validator from the last response (FR-009). |

**Constraints**
- `interval_minutes IN (5, 15, 30, 60)`.
- `auth_type = NONE` implies no `ChannelFeedCredential` row.
- `paused_reason` is null exactly when `is_paused` is false.
- `on_company_network` and `url` may change only through the permission helper in R10.

**Indexes**: `(realm_id, stream_id)` for the channel feeds panel (FR-021); a partial index on `next_fetch_at` where `is_paused = false` for the scheduler.

**State transitions**

```text
active --(manual pause)--> paused(MANUAL) --(resume)--> active
active --(7 days of failures)--> paused(FAILURES) --(edit or resume, fetch succeeds)--> active
active --(channel archived or unusable)--> paused(CHANNEL_UNAVAILABLE) --(channel restored, resume)--> active
import --> paused(NEEDS_CREDENTIALS) --(credential entered, resume)--> active
```

## ChannelFeedItem

One source item seen by a feed. Source: spec "Feed Item".

| Field | Type | Notes |
|-------|------|-------|
| `feed` | FK `ChannelFeed`, `CASCADE` | Deleting a feed removes its items (spec Assumptions). |
| `item_key` | CharField, 64 (SHA-256 hex) | Hash of the identifier, falling back to the link, then to title and publication date (spec Edge Cases). |
| `posted_message` | FK `Message`, `SET_NULL`, nullable | Null when the item was recorded as seen but not posted (saved before the first fetch, or beyond the per-fetch limit as "and N more"). |
| `first_seen_at` | datetime | |

**Constraints**: `UniqueConstraint(feed, item_key)`. This is what guarantees FR-008 and SC-003: an item is recorded before posting and never posted twice.

**Note**: The item key is hashed so that the unique index has a fixed size, regardless of how long source identifiers are.

## ChannelFeedCredential

Write-only credentials for one feed. Source: spec "Feed Credential".

| Field | Type | Notes |
|-------|------|-------|
| `feed` | OneToOne `ChannelFeed`, `CASCADE` | |
| `ciphertext` | BinaryField | Fernet token over a JSON object (`{"username": ..., "password": ...}` or `{"header_name": ..., "header_value": ...}`). |
| `key_version` | smallint, default 1 | Reserved for rotation (R4). |

**Rules**
- No serializer, API response, export, notice, or log line reads this table. Responses return only the auth type and a `has_credential` boolean (FR-027).
- Rows are deleted with the feed (spec Assumptions, Retention).

## FeedLinkSecret

The per-user secret used to sign feed links. Source: spec "Feed-link secret".

| Field | Type | Notes |
|-------|------|-------|
| `user` | OneToOne `UserProfile`, `CASCADE` | |
| `secret` | CharField, 64 (hex of 32 random bytes) | Stored as plain text, as `UserProfile.api_key` is (R5). |
| `created_at` | datetime | Changes on each reset. |

Reset replaces `secret` in place. Rows are created on first use of a feed link, not at account creation.

## Feed Bot

A realm internal bot (`UserProfile` with `is_bot = True`), created by `setup_realm_internal_bots` and by a backfill migration (R9). It has no `bot_owner` and is not tied to a person.

## Relationships

```text
Realm 1---* ChannelFeed *---1 Stream
ChannelFeed 1---* ChannelFeedItem *---0..1 Message
ChannelFeed 1---0..1 ChannelFeedCredential
ChannelFeed *---0..1 UserProfile (creator)
ChannelFeed *---0..1 Message (notice)
UserProfile 1---0..1 FeedLinkSecret
Realm 1---1 can_add_feeds_group (UserGroup)
```

## Validation rules from requirements

| Rule | Where enforced | Source |
|------|----------------|--------|
| Address uses HTTP or HTTPS only | Action layer, before saving | FR-002 |
| Interval in {5, 15, 30, 60} | Action layer and `CheckConstraint` | FR-002 |
| Credential required for auth types other than NONE | Action layer | FR-002 |
| Authenticated feed refused when the encryption key is unset | Action layer, before saving | FR-029 |
| Only owners and administrators set the company-network mark or change its address | Permission helper (R10) | FR-025 |
| Credential values never in responses, exports, notices, logs | Serializer allow-list; tests in every output path | FR-026 to FR-028 |
| Items never posted twice | `UniqueConstraint(feed, item_key)` | FR-008, SC-003 |
| Feed link returns only messages the user can see | Message-fetch path with the user's profile (R7) | FR-034 |
