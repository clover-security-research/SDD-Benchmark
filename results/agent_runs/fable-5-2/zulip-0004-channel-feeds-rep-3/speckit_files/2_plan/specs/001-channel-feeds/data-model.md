# Data Model: Channel Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/channel_feeds.py` and are re-exported
from `zerver/models/__init__.py`. One migration adds the tables, the
realm setting (with backfill) and the audit-log foreign key; see
`docs/subsystems/schema-migrations.md`. Field names are proposals in the
repository's naming style.

## ChannelFeed

An organization-owned subscription of one channel topic to one external
feed address.

| Field | Type | Notes |
|---|---|---|
| `id` | auto | |
| `realm` | FK `Realm`, cascade | owner; every query filters by it |
| `stream` | FK `Stream`, cascade | destination channel (deleting the channel removes the feed) |
| `name` | text, max 100 | default: feed title |
| `url` | text, max 2048 | `http`/`https`, no userinfo; full value shown only to administrators and maintainers |
| `topic_template` | text, max `MAX_TOPIC_NAME_LENGTH` | may contain `{feed}` and `{author}` |
| `interval_minutes` | small int | one of 5, 15, 30, 60; default 15 |
| `auth_type` | small int enum | `NONE`, `BASIC`, `HEADER_TOKEN` |
| `needs_credentials` | bool | set when credentials were discarded, lost or not yet entered |
| `is_company_network` | bool | default false; administrators only; never set by import |
| `creator` | FK `UserProfile`, null, `SET_NULL` | reference only; grants nothing |
| `date_created` | datetime | |
| `paused` | bool | |
| `pause_reason` | small int enum, null | `MANUAL`, `FAILING`, `CHANNEL_ARCHIVED`, `NEEDS_CREDENTIALS` |
| `next_fetch_at` | datetime, indexed | scheduler cursor |
| `last_fetch_at` | datetime, null | |
| `last_status` | text, max 32 | closed set of categories (research R10) |
| `consecutive_failures` | int | |
| `first_failure_at` | datetime, null | start of the current failure run |
| `failure_notice_message_id` | int, null | the single health notice, for later edit |
| `http_etag`, `http_last_modified` | text, null | conditional-request validators; cleared when `url` changes |

**Indexes and constraints**

- Index on (`paused`, `next_fetch_at`) for the scheduler.
- Index on (`realm`, `stream`) for the panel and administrator list.
- No uniqueness on (`stream`, `topic_template`, `url`): duplicates are
  allowed with a warning.

**Validation**

- `url`: scheme, host present, no username/password, length; address
  rules are applied at fetch time, not stored.
- `topic_template`: only `{feed}` and `{author}` placeholders; the
  resolved topic is truncated with `truncate_topic` and must be
  accepted by the channel's topic rules.
- `interval_minutes`: member of the allowed set.
- Per-realm count ≤ `settings.MAX_CHANNEL_FEEDS_PER_REALM`.
- `is_company_network` may be true only when the server capability is
  on and the acting user is a realm administrator.

**State transitions**

```text
            create
              │
              ▼
          ┌────────┐  pause (maintainer)            ┌────────────────┐
          │ active │ ─────────────────────────────▶ │ paused: manual │
          │        │ ◀───────────────────────────── │                │
          └────────┘  resume (maintainer)           └────────────────┘
            │   ▲
 3 failures │   │ success: counters cleared
 (1 notice) ▼   │
          ┌─────────┐  failing for 7 days   ┌─────────────────┐
          │ failing │ ────────────────────▶ │ paused: failing │ ─ resume ─▶ active
          └─────────┘  (notice edited)      └─────────────────┘

 channel archived            ─▶ paused: channel archived (not resumed by unarchive)
 credentials discarded/lost  ─▶ needs_credentials = true; fetches report
                                `needs_credentials` and send nothing
 imported with auth type     ─▶ paused: needs credentials
 channel deleted             ─▶ row removed (cascade)
```

Editing `url`, `stream`, `topic_template` or any other field never
creates a new row, so `ChannelFeedItem` rows are kept (FR-024).

**Serialization**

- `to_api_dict()` → the public shape in
  [contracts/rest-api.md](./contracts/rest-api.md): includes `url_host`,
  `auth_type`, `has_credentials`, `needs_credentials`; never `url`, never
  anything from `ChannelFeedCredential`.
- `url` is added only by the detail endpoint after the maintainer check.

## ChannelFeedCredential

Write-only secret material for one feed.

| Field | Type | Notes |
|---|---|---|
| `channel_feed` | one-to-one `ChannelFeed`, cascade, primary key | |
| `origin` | text | `scheme://host:port` the credentials were entered for |
| `ciphertext` | binary | AES-256-GCM of the credential payload; associated data = feed id + origin |
| `nonce` | binary (12 bytes) | random per write |
| `key_fingerprint` | text | identifies the server key used |
| `date_updated` | datetime | |

Payload (inside the ciphertext only): for Basic, username and password;
for Header token, header name and value.

**Rules**

- Created or replaced only by create/update requests that carry new
  credentials; requires `settings.CHANNEL_FEEDS_CREDENTIALS_KEY`.
- Deleted whenever the feed's `url` origin changes by any path, when
  `auth_type` becomes `NONE`, or with the feed.
- Read only by the function that builds request headers for a hop whose
  origin equals `origin`.
- Not referenced by any serializer, event, audit record, export or log.

## ChannelFeedItem

The memory that an item of a feed has been seen.

| Field | Type | Notes |
|---|---|---|
| `id` | auto (bigint) | |
| `channel_feed` | FK `ChannelFeed`, cascade | |
| `item_key` | char(64) | SHA-256 of the type-tagged identifier (research R9) |
| `message_id` | int, null | message posted for it; null if only remembered |
| `date_seen` | datetime | |

**Constraint**: unique (`channel_feed`, `item_key`). The row and its
message are written in one transaction.

## UserFeedLinkSecret

| Field | Type | Notes |
|---|---|---|
| `user_profile` | one-to-one `UserProfile`, cascade, primary key | |
| `secret` | binary (32 bytes) | random; replaced on reset |
| `date_updated` | datetime | |

Never returned by any endpoint and excluded from exports. A feed link is
not stored; it is valid while its signature matches this secret and the
user and realm are active.

## Realm (existing, modified)

| Field | Type | Notes |
|---|---|---|
| `can_add_channel_feeds_group` | FK `UserGroup`, restrict | registered in `REALM_PERMISSION_GROUP_SETTINGS`; default `role:members`; everyone-group not allowed; backfilled for existing realms |

## RealmAuditLog (existing, modified)

- New nullable FK `modified_channel_feed` (`SET_NULL`), following
  `modified_channel_folder`.
- New `AuditLogEventType` values: `CHANNEL_FEED_CREATED`,
  `CHANNEL_FEED_UPDATED`, `CHANNEL_FEED_DELETED`,
  `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `USER_FEED_LINKS_RESET`.
- `extra_data` whitelist: `feed_id`, `name`, `stream_id`, `url_host`,
  `changed_fields` (names only), `is_company_network` old/new.

## Server settings (not stored in the database)

| Setting | Default | Purpose |
|---|---|---|
| `CHANNEL_FEEDS_ENABLED` | `True` | whole feature on/off (incoming feeds and feed links) |
| secret `channel_feeds_credentials_key` | unset | enables saving feeds with authentication |
| `CHANNEL_FEEDS_COMPANY_NETWORK_ENABLED` | `False` | operator opt-in |
| `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES` | `[]` | CIDR scope for marked feeds |
| `MAX_CHANNEL_FEEDS_PER_REALM` | `500` | per-organization limit |
| `FEED_BOT` | `feed-bot@zulip.com` | system sender |
| rate-limit rules | see research R17 | |

## Derived, non-persistent values

- **Feed link**: `https://<realm host>/feed/<view path>.<atom|json>?u=<user id>&sig=<signature>`.
- **Canonical view**: normalized narrow terms used for signing and for
  cache keys (research R14, R16).
- **Cached feed response**: memcached entry keyed by realm, canonical
  view, format and audience; lifetime 300 seconds.

## Relationships

```text
Realm 1 ── * ChannelFeed * ── 1 Stream
                 │ 1
                 ├── 0..1 ChannelFeedCredential
                 └── *    ChannelFeedItem ── 0..1 Message (by id)
UserProfile 1 ── 0..1 UserFeedLinkSecret
UserProfile 1 ── *    ChannelFeed (creator, reference only)
Realm 1 ── 1 UserGroup (can_add_channel_feeds_group)
```
