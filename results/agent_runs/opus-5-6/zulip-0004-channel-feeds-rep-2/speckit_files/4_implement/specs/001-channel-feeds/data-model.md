# Data Model: Channel Feeds

Phase 1 output for [plan.md](./plan.md). Reasons for these choices are in [research.md](./research.md) (R-numbers).

New models live in `zerver/models/channel_feeds.py` and are re-exported from `zerver/models/__init__.py`.

## ChannelFeed

One subscription of a channel topic to a feed address.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm, CASCADE | Always equal to `channel.realm` |
| `channel` | FK Stream, CASCADE | Deleting a channel permanently deletes its feeds; archiving doesn't |
| `creator` | FK UserProfile, null, SET_NULL | For display, and for the creator rule in FR-029. No permission without current access |
| `name` | CharField(100) | Default: feed title |
| `topic_pattern` | CharField(200) | May contain `{feed}` and `{author}`. The result is shortened to the topic length limit when posting |
| `interval_minutes` | PositiveSmallInteger | 5, 15, 30 or 60; default 15 |
| `encrypted_address` | BinaryField, null | R7. Null only for imported feeds that need an address |
| `address_host` | CharField(255) | Host, and port if not the default. The only part ever shown |
| `address_is_private` | Boolean | FR-014 |
| `auth_type` | PositiveSmallInteger | 1 none, 2 basic, 3 header token |
| `encrypted_credentials` | BinaryField, null | Encrypted JSON: `{username, password}` or `{header_name, header_value}` |
| `on_company_network` | Boolean, default false | FR-031 |
| `pause_reason` | PositiveSmallInteger, null | Null means active. 1 paused by a person, 2 failing for 7 days, 3 needs setup |
| `next_fetch_at` | DateTime | Due time |
| `fetch_generation` | PositiveInteger, default 0 | Increased by every edit that affects fetching or posting, and by every claim. Results from an older generation are discarded |
| `validator_etag`, `validator_last_modified` | CharField(512), default "" | Cleared when the address or credentials change |
| `newest_item_date` | DateTime, null | Newest date processed; never moves backwards |
| `rebaseline_pending` | Boolean, default false | Set when a person changes the address after items were processed (R3) |
| `last_fetch_at`, `last_success_at` | DateTime, null | |
| `consecutive_failures` | PositiveInteger, default 0 | |
| `failing_since` | DateTime, null | First failure of the current run |
| `last_failure_cause` | PositiveSmallInteger, null | See below |
| `last_failure_http_status` | PositiveSmallInteger, null | |
| `last_failure_response` | CharField(500), default "" | Redacted plain text. Returned only by the detail endpoint (FR-037) |
| `failure_notice_message_id` | BigInteger, null | Not a foreign key, because the message may be deleted, or moved to the archive table by a retention policy |
| `date_created` | DateTime | |

**Indexes**

- `(next_fetch_at)` where `pause_reason IS NULL`: for claiming due feeds.
- `(realm, channel)`: for the panels and the "last feed in this channel" check.

There is no uniqueness constraint on address, channel and topic: FR-063 prevents duplicates only on import, and an address can't be compared inside the database.

**Validation**

- `address`: `http` or `https`, with a host, at most 2,048 characters, no control characters. User info can't be combined with `auth_type` other than none.
- Header name: an HTTP token, not in the refused list: `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Keep-Alive`, `TE`, `Trailer`, `Upgrade`, `Expect`, `Range`, `Cookie`, `User-Agent`, `Accept`, `Accept-Encoding`, `Forwarded`, `Via`, and anything starting with `If-`, `Proxy-`, `X-Forwarded-` or `X-Smokescreen-`.
- Header value, username and password: no control characters, at most 2,048 characters. A Basic username can't contain `:`.
- `on_company_network` can be true only if `company_network_feeds_available(realm)` and the person setting it is an administrator.
- At most `CHANNEL_FEEDS_MAX_PER_REALM` feeds per realm, counted while holding a lock on the realm row.

**Derived values** (not stored)

- `needs_address`: `encrypted_address` is null.
- `needs_credentials`: `auth_type` isn't none and `encrypted_credentials` is null.
- `status`: `needs_setup`, `paused`, `paused_failing`, `failing` (at least one failure), `pending` (never fetched) or `ok`.

### What each change does

| Change | Credentials | Company-network mark | Validators | `rebaseline_pending` | `fetch_generation` |
|---|---|---|---|---|---|
| Address, by an administrator | Discarded; new ones may be sent in the same request | Kept only if the request sends `on_company_network: true` | Cleared | True if any item was processed | +1 |
| Address, by anyone else | Discarded, as above | Removed | Cleared | As above | +1 |
| Address, by a permanent redirect | Kept | Kept | Cleared | Unchanged | Unchanged |
| Credentials or `auth_type` | Replaced | Kept | Cleared | Unchanged | +1 |
| Channel, topic or name | Kept | Kept | Kept | Unchanged | +1 |
| Interval, privacy label | Kept | Kept | Kept | Unchanged | Unchanged |
| Pause or resume | Kept | Kept | Kept | Unchanged | +1 |

If the address changes and `auth_type` still needs credentials that weren't sent, the feed is saved with `pause_reason = needs setup`.

### State transitions

```text
            create                         import without address or credentials
              │                                          │
              ▼                                          ▼
          ┌────────┐   person pauses   ┌────────┐   ┌─────────────┐
          │ active │ ────────────────▶ │ paused │   │ needs setup │
          │        │ ◀──────────────── │        │   │             │
          └────────┘   person resumes  └────────┘   └─────────────┘
           │      ▲                                    │       ▲
  7 days   │      │ person resumes      missing values │       │ address changed,
  failing  ▼      │                     supplied, then │       │ credentials needed
          ┌────────────────┐            resumed        │       │ but not supplied
          │ paused_failing │                           ▼       │
          └────────────────┘                         active ───┘
```

- Resuming sets `next_fetch_at = now` and clears the failure fields. It is refused while the feed needs setup.
- An archived channel, a deactivated realm, a plan without the feature, `CHANNEL_FEEDS_ENABLED = False` or a missing key stops fetching **without** changing the feed. The claiming query excludes these feeds.

### Failure causes

`http_error`, `connection_failed`, `dns_failed`, `tls_failed`, `timed_out`, `too_large`, `too_many_redirects`, `redirect_other_site`, `destination_not_permitted`, `company_network_unavailable`, `not_a_feed`, `unsupported_encoding`.

These are also the subgroups of the failure statistic (R17). For `redirect_other_site`, the new host is kept in `last_failure_response`.

## ChannelFeedItem

Remembers that a feed has processed an item.

| Field | Type | Notes |
|---|---|---|
| `feed` | FK ChannelFeed, CASCADE | |
| `item_key` | BinaryField(32) | SHA-256 identity (R3) |
| `message_id` | BigInteger, null | Message posted for the item; null if remembered only |
| `date_processed` | DateTime | |

**Constraint**: unique `(feed, item_key)`, which also serves lookups. Rows survive every edit.

## UserFeedLinkSecret

| Field | Type | Notes |
|---|---|---|
| `user_profile` | OneToOne UserProfile, CASCADE | |
| `secret` | BinaryField(32) | `secrets.token_bytes(32)` |
| `date_created` | DateTime | |

Created when a link is first copied, replaced by a reset, deleted when the user is deactivated. Never returned, cached or exported.

## Changes to existing models

| Model | Change |
|---|---|
| `Realm` | FK `can_add_feeds_group` (R10); methods `channel_feeds_available()` and `company_network_feeds_available()` |
| `RealmAuditLog` | New event types below. No new column: the channel goes in the existing `modified_stream`, and the feed ID in `extra_data`, so the log outlives the feed and this very large table needs no migration |
| `UserProfile` | New row for `feed-bot@zulip.com` in the system bot realm |

### Audit log events (FR-067)

| Name | Value | `extra_data` |
|---|---|---|
| `CHANNEL_FEED_CREATED` | 1101 | `{feed_id}` |
| `CHANNEL_FEED_UPDATED` | 1102 | `{feed_id, changed_fields: [names only]}` |
| `CHANNEL_FEED_DELETED` | 1103 | `{feed_id}` |
| `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` | 1104 | `{feed_id, old_value, new_value}` |
| `CHANNEL_FEEDS_EXPORTED` | 1105 | `{count}` |
| `CHANNEL_FEEDS_IMPORTED` | 1106 | `{created, paused, skipped, rejected}` |
| `USER_FEED_LINKS_RESET` | 1107 | `{}`, with `modified_user` |

Changes made by the system (a 7-day pause, a permanent redirect) are logged as `CHANNEL_FEED_UPDATED` with `acting_user = None`. `RealmAuditLog` is part of realm exports, which is why no host, name or address is recorded in it.

## Migrations

All must be safe while the previous release is still running (`docs/subsystems/schema-migrations.md`). Numbers start after 0818.

1. `Realm.can_add_feeds_group`, nullable.
2. Set its default for existing realms, in batches.
3. Make it non-null.
4. Create `ChannelFeed`, `ChannelFeedItem` and `UserFeedLinkSecret`.
5. Create the Feed Bot if the system bot realm exists.

Step 3 follows the existing pattern for realm group settings (0681–0683). Old code that creates a realm after step 3 but before the deploy would fail, which is the known risk of that pattern. Follow the current guidance in `schema-migrations.md` on splitting it across deploys.

## Visibility of each field

| | List API and events | Detail API | Audit log | OPML | Realm export |
|---|---|---|---|---|---|
| Address | Host only | Host only | – | If not private | – |
| Credentials | `has_credentials` | `has_credentials` | – | Auth type only | – |
| Failure status | Yes | Yes | – | – | – |
| Failure response | – | Maintainers; administrators only for company-network feeds | – | – | – |
| Feed-link secret | – | – | – | – | – |
