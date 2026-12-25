# Data Model: Channel Feeds

New models live in `zerver/models/channel_feeds.py`. Reasons are in [research.md](research.md).

## ChannelFeed

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm, cascade | |
| `stream` | FK Stream, cascade | Must be in `realm` |
| `creator` | FK UserProfile, `SET_NULL`, null | Never changed by edits; deactivation does not clear it |
| `date_created` | datetime | |
| `name` | char(100) | Default: feed title |
| `topic_template` | char(200) | May contain `{feed}`, `{author}`; may be empty |
| `interval_minutes` | small int | 5, 15 (default), 30 or 60 |
| `url` | text, null | Set only when the address is not private |
| `encrypted_url` | binary, null | Set only when it is private |
| `host` | char(255) | Host, with any non-default port, shown to users; never user information, path or query |
| `is_private_url` | bool | |
| `auth_type` | small int | 1 none, 2 basic, 3 header |
| `auth_header_name` | char(100), empty | Only for header |
| `encrypted_credentials` | binary, null | Includes the site it is for (R8) |
| `on_company_network` | bool, default false | |
| `pause_reason` | small int, null | null = running; 1 manual, 2 failures, 3 needs secrets |
| `fetch_generation` | int, default 0 | Discards stale results |
| `next_check_at` | datetime | |
| `etag`, `last_modified` | text, empty | Cleared on address change; capped at 1,000 characters |
| `last_checked_at`, `last_success_at` | datetime, null | |
| `catch_up_before` | datetime, null | Set to `last_success_at` on address change (FR-024) |
| `consecutive_failures` | int, default 0 | |
| `failing_since` | datetime, null | |
| `last_error` | small int, null | Code from the list below |
| `last_http_status` | small int, null | |
| `failure_notice_message_id` | bigint, null | Plain integer, not a FK, so message deletion is unaffected |

**Constraints**: exactly one of `url` and `encrypted_url` is set; `encrypted_credentials` is null when `auth_type` is none; valid interval.

**Indexes**: partial on `next_check_at` where `pause_reason IS NULL`; `(realm, stream)`.

**Private classification** (default when the user makes no choice): user information, any query string, or a path segment of 16 or more characters that mixes letters and digits or is hexadecimal. A UUID counts.

**`last_error` codes**: DNS failure, connection failure, TLS error, timeout, too large, too many redirects, address not allowed, HTTP error, not a feed, authentication refused, secrets unavailable, internal error.

## ChannelFeedItem

| Field | Type | Notes |
|---|---|---|
| `feed` | FK ChannelFeed, cascade | |
| `identifier_hash` | binary(32) | SHA-256 (R6) |
| `first_seen_at` | datetime | |
| `message_id` | bigint, null | Null when remembered but not posted. Not a FK |

**Constraint**: unique `(feed, identifier_hash)`. This is the at-most-once guarantee.

## FeedLinkSecret

| Field | Type | Notes |
|---|---|---|
| `user_profile` | OneToOne UserProfile, cascade | |
| `secret` | char(64) | `secrets.token_hex(32)`; replaced by reset |

Created when the user first copies a signed link. Deactivation does not delete it; requests check `is_active`.

## Changes to existing models

- `Realm.can_add_channel_feeds_group`: FK UserGroup, `RESTRICT`. `GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False, default_group_name=MEMBERS)`. Disallowing Everyone also makes the permission check refuse guests in custom groups.
- `AuditLogEventType`: `CHANNEL_FEED_CREATED` 1101, `_UPDATED` 1102, `_DELETED` 1103, `_COMPANY_NETWORK_CHANGED` 1104, `CHANNEL_FEEDS_EXPORTED` 1105, `_IMPORTED` 1106, `USER_FEED_LINKS_RESET` 1107. `extra_data` holds feed ID, channel ID and changed field *names* only.

## Migrations

1. Create the three tables.
2. Add nullable `can_add_channel_feeds_group`; 3. backfill per realm in batches; 4. make it non-null. Same three steps as `0764`–`0766`. All are safe to run while the server is up.

## State transitions

```text
            save                       success
 (new) ──────────────▶ pending ─────────────────▶ healthy ◀──┐
                          │ failure          failure│        │ success (counters reset,
                          ▼                         ▼        │  notice id cleared)
                       failing(n) ─────────────────────────▶─┘
                          │  n = 3 → post one notice
                          │  next failure ≥ 7 days after failing_since
                          ▼
                 paused (failures), notice edited

 any running state ── pause ──▶ paused (manual)
 any running state ── secrets missing or undecryptable ──▶ paused (needs secrets)
 paused ── resume ──▶ previous health, counters reset, next_check_at = now
          (refused while secrets are missing)
```

- **Archived channel**: the claim query skips it. No state changes, no notice.
- **Feature or plan off**: the claim query skips the organization. No state changes.
- **Notice deleted**: post a new one when it would have been edited.

## Rules for one successful check

Applied to unrecognized items, oldest first when posting:

1. `last_success_at` is null: post the 3 newest, remember the rest.
2. `catch_up_before` is set: remember items undated or dated at or before it; continue with the rest; then clear it.
3. Otherwise: post up to 10; remember the rest and post one "and N more" message. When there are more than 10, the 10 newest are posted.

A 304 is a success with no items and does not clear `catch_up_before`.

Changing the address before the first success leaves rule 1 in force.

## Rules for changing an address

| Change | Credentials | Company-network mark | Other |
|---|---|---|---|
| Same scheme, host and port | Kept | Kept | Conditional state cleared, `catch_up_before` set |
| Another site, by an administrator | Discarded unless entered in the same request | Kept unless they clear it | Same |
| Another site, by anyone else | Discarded unless entered in the same request | Removed | Same |
| Permanent redirect, same site | Kept | Kept | Only the leading run of 301/308 hops is saved, after a successful parse |
| Permanent redirect, another site | Discarded; paused as needing secrets | Removed | Same |
| Temporary redirect | Not sent to another site | Same rules checked per hop | Address unchanged |

If credentials are discarded by a person's edit and no authentication is chosen, the feed is paused as needing secrets. Changing authentication to "none" clears that state.
