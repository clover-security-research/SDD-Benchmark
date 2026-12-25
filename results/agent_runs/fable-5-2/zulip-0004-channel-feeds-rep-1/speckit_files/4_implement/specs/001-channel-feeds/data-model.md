# Data Model: Channel Feeds

**Date**: 2026-12-25 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/channel_feeds.py` (exported from
`zerver/models/__init__.py`). Each table needs a schema migration; the Feed
Bot needs a data migration. Constants follow the repository's
`IntegerChoices`/class-constant style.

## ChannelFeed

One external feed posting into one channel topic. Owned by the organization.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm, CASCADE | Always equals `stream.realm`. |
| `stream` | FK Stream, CASCADE | Destination channel; deleting the channel deletes its feeds. |
| `creator` | FK UserProfile, SET_NULL, null | For reference only; confers nothing once inactive. |
| `name` | CharField(100) | Defaults to feed title. |
| `url` | TextField (max 2048, validated) | `http`/`https` only, no userinfo. Shown in full only to creator and administrators. |
| `feed_title` | CharField(200), default "" | Last title read from the source; fills `{feed}`. |
| `topic_template` | CharField(60) | May contain `{feed}` and `{author}`. |
| `interval_minutes` | PositiveSmallInteger | One of 5, 15, 30, 60; default 15. |
| `auth_type` | PositiveSmallInteger | `NONE=1`, `BASIC=2`, `HEADER=3`. |
| `auth_header_name` | CharField(100), null | Only for `HEADER`; not secret. |
| `is_company_network` | Boolean, default False | Set only by owners/administrators where the server allows it. |
| `paused` | Boolean, default False | |
| `paused_reason` | PositiveSmallInteger, null | `MANUAL`, `FAILURES`, `CHANNEL_ARCHIVED`, `NEEDS_CREDENTIALS`. |
| `needs_credentials` | Boolean, default False | Set by OPML/organization import. |
| `http_etag`, `http_last_modified` | CharField(256), null | Validators for conditional requests; cleared when `url` changes. |
| `next_fetch_time` | DateTimeField, indexed | Scheduler claim key. |
| `last_fetch_time` | DateTimeField, null | |
| `last_fetch_status` | PositiveSmallInteger | `NEVER`, `OK`, `FAILING`. |
| `last_error_code` | CharField(40), null | Code from research R-17; never response text. |
| `last_http_status` | PositiveSmallInteger, null | |
| `consecutive_failures` | PositiveInteger, default 0 | |
| `first_failure_time` | DateTimeField, null | Start of the current failure run. |
| `failure_notice_message_id` | Integer, null | The one notice of the current failure run. |
| `date_created` | DateTimeField | |

Indexes: (`realm`, `stream`); partial index on `next_fetch_time` where not
`paused`.

Validation (shared by add, edit, OPML import; `zerver/lib/channel_feeds/validation.py`):

- URL scheme `http`/`https`, no embedded username/password, length limit.
- `auth_type != NONE` requires the credentials key, and `https` unless
  `is_company_network`.
- `is_company_network=True` requires the server switch and an
  owner/administrator actor.
- Destination channel: actor passes `access_stream_for_send_message`;
  channel not archived.
- Interval in the allowed set; topic template non-empty and within length.

State transitions:

```text
            add/import                  3 failures            7 days failing
 (none) ───────────────▶ active/OK ───────────────▶ FAILING ────────────────▶ paused(FAILURES)
                          ▲   │  ▲  success             │ success (reset)
              resume      │   │  └──────────────────────┘
 paused(MANUAL) ◀─────────┘   │ pause
 paused(CHANNEL_ARCHIVED) ◀── channel archived      (resume allowed after unarchive)
 paused(NEEDS_CREDENTIALS) ◀─ import with auth      (resume requires credentials entered)
 any ── delete / channel deleted ──▶ (removed, items cascade)
```

Edit side effects (applied in one transaction, in `zerver/actions/channel_feeds.py`):

- `url` origin, `auth_type` or `auth_header_name` changes without new
  credentials in the same request → credential row deleted, `auth_type=NONE`.
- `url` changes by a non-administrator → `is_company_network=False`.
- `url` changes → conditional-request validators cleared; item records kept.
- Permanent redirect → `url` updated, **unless** the feed has credentials or
  the company-network mark and the new location is on a different host
  (then: failed fetch, `moved_with_credentials` / `blocked_address`).

## ChannelFeedCredential

Write-only secrets for one feed. Never serialized, never exported.

| Field | Type | Notes |
|---|---|---|
| `feed` | OneToOne ChannelFeed, CASCADE | |
| `origin` | CharField(300) | `scheme://host:port` the secrets were entered for. |
| `ciphertext` | BinaryField | AES-GCM of `{username, password}` or `{value}`; associated data = realm ID, feed ID, origin. |
| `nonce` | BinaryField | |

Rules: readable only by the fetcher module; attached to a request only when
the request origin equals `origin`; listed in `NON_EXPORTED_TABLES`.

## ChannelFeedItem

Memory that an item was seen, and the message it produced.

| Field | Type | Notes |
|---|---|---|
| `feed` | FK ChannelFeed, CASCADE | |
| `item_key` | CharField(64) | SHA-256 of the item identity (research R-03). |
| `message` | FK Message, SET_NULL, null | Null for items remembered but not posted. |
| `first_seen` | DateTimeField | |

Unique constraint (`feed`, `item_key`). Never deleted by edits, pause/resume
or address changes; no pruning in this version.

## FeedLinkSecret

| Field | Type | Notes |
|---|---|---|
| `user_profile` | OneToOne UserProfile, CASCADE | |
| `secret` | CharField(64) | Random; created on first link; replaced on reset. |
| `date_changed` | DateTimeField | |

Never returned by any API, event or export (`NON_EXPORTED_TABLES`).

## Changes to existing models and settings

- `Realm.can_add_channel_feeds_group`: FK to `UserGroup` (RESTRICT), entry in
  `Realm.REALM_PERMISSION_GROUP_SETTINGS` (default Members; not Everyone).
  Migration backfills the Members system group for existing realms.
- `AuditLogType`: `CHANNEL_FEED_CREATED`, `CHANNEL_FEED_UPDATED`,
  `CHANNEL_FEED_DELETED`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`,
  `USER_FEED_LINKS_RESET`. `extra_data`: feed ID, channel ID and names of
  changed fields — never an address or credential value.
- System bot: `FEED_BOT = "feed-bot@zulip.com"`; `INTERNAL_BOTS` and
  `CROSS_REALM_BOT_EMAILS` entries; data migration creating the account in
  the internal realm.
- Settings: `CHANNEL_FEEDS_ENABLED`, `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK`,
  `CHANNEL_FEEDS_COMPANY_NETWORK_RANGES`; secret
  `channel_feeds_credentials_key`; four rate-limit domains (research R-12).
- Analytics: three `LoggingCountStat`s (research R-15).
- Queue: `channel_feeds`.

## Derived (not stored) entities

- **Feed link**: `(realm, user | public, canonical narrow, format)`; exists
  only as a URL. Validity = signature over the canonical narrow with the
  user's current `FeedLinkSecret`.
- **Reused feed response**: cache entry, 300 s, in the `shared-channel` or
  `web-public` class only (research R-10).

## API representation of a feed

Fields returned in lists, register state and events: `id`, `stream_id`,
`name`, `url_host`, `topic_template`, `interval_minutes`, `auth_type`,
`auth_header_name`, `is_company_network`, `paused`, `paused_reason`,
`needs_credentials`, `last_fetch_status`, `last_error_code`,
`last_http_status`, `creator_id`, `date_created`.
`url` and `last_fetch_time` are returned only by the single-feed endpoint
(`url` only to creator and administrators). No field derived from
`ChannelFeedCredential` other than its existence via `auth_type`.
