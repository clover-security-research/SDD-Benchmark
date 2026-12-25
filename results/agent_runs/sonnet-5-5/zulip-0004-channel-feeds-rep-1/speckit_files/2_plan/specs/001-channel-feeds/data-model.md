# Data Model: Channel Feeds

## ChannelFeed (`zerver/models/channel_feeds.py`)
| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | |
| realm | FK Realm, CASCADE, indexed | feeds never cross organizations |
| name | CharField(100) | default: feed title |
| url | TextField | scheme + host + path only (FR-015); validated `http`/`https` |
| encrypted_credentials | BinaryField, null | Fernet blob: auth secrets and URL query/userinfo (R4, R5); never serialized |
| authentication_type | SmallInt enum | NONE=0, BASIC=1, HEADER_TOKEN=2 |
| channel | FK Stream, CASCADE | |
| topic_template | CharField(`MAX_TOPIC_NAME_LENGTH`) | empty ⇒ feed title; supports `{feed}`, `{author}` |
| interval_minutes | SmallInt | one of 5, 15, 30, 60; default 15 |
| is_company_network | Boolean default False | admin-only (FR-025) |
| paused | Boolean default False | |
| pause_reason | SmallInt enum, null | USER, FAILING_7_DAYS, CHANNEL_UNAVAILABLE, NEEDS_CREDENTIALS, CREDENTIALS_UNREADABLE |
| creator | FK UserProfile, SET_NULL, null | display only (FR-013); never used for authorization of fetches |
| date_created | DateTimeField | |
| next_fetch_at | DateTimeField, indexed | |
| last_fetch_at | DateTimeField, null | |
| last_status | CharField(32) | machine cause: ok, not_modified, http_<code>, timeout, too_large, not_a_feed, redirects, connection, credentials_unreadable, … |
| last_status_http_code | SmallInt null | |
| consecutive_failures | SmallInt default 0 | |
| first_failure_at | DateTimeField null | for the 7-day pause |
| failure_notice_message_id | BigInteger null | the one notice, edited on pause (FR-012) |
| etag, last_modified | CharField null | source validators |
| title_from_source | CharField null | last parsed feed title |

Constraints/indexes: `(realm, channel)`; partial index on `(next_fetch_at) WHERE paused = false`; `CheckConstraint(interval_minutes in (5,15,30,60))`.

Validation: name ≤100; URL scheme/host required, ≤2000 chars, no whitespace; channel must be accessible to the editor and not archived; topic ≤ limit after substitution; authentication fields required together with type; `is_company_network` only settable by admins/owners; auth refused if `CHANNEL_FEED_CREDENTIALS_KEY` unset.

**Public representation (API/events/audit/logs)**: `id, name, url (host+path), has_secret_url_parts, authentication_type, has_credentials, channel_id, topic, interval_minutes, is_company_network, paused, pause_reason, creator_id, last_fetch_status, last_fetch_time, consecutive_failures`.

### State machine
`active → (3 consecutive failures) active + notice posted → (failures ≥7 days) paused(FAILING_7_DAYS) + notice edited`; any success ⇒ failures reset to 0, notice flag cleared (a later streak may post a new notice). User pause/resume toggles `paused`; resume resets `first_failure_at`. Channel archived/Bot cannot post ⇒ paused(CHANNEL_UNAVAILABLE). Missing/undecryptable credentials ⇒ paused(CREDENTIALS_UNREADABLE | NEEDS_CREDENTIALS).

## ChannelFeedItem
| Field | Type | Notes |
|---|---|---|
| feed | FK ChannelFeed, CASCADE | |
| item_hash | CharField(64) | SHA-256 of guid (fallback link) |
| message_id | BigInteger null | posted message, if any |
| date_seen | DateTimeField | |

Unique `(feed, item_hash)`; this is the cross-fetch/cross-channel-move dedup (history follows the feed id, not the channel). Pruning: items not present in the source for >90 days are deleted by the nightly cleanup, never items still in the source.

## Realm / User additions
- `Realm.can_add_feeds_group` — FK `UserGroup` (`GroupPermissionSetting`, nobody allowed, everyone not allowed, default Members).
- `UserProfile.feed_link_secret` — CharField(43) unique-null, URL-safe random; replaced by reset (R7).
- `AuditLogEventType`: `CHANNEL_FEED_CREATED`, `CHANNEL_FEED_UPDATED` (extra_data lists changed field *names* only), `CHANNEL_FEED_DELETED`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `USER_FEED_LINKS_RESET`.
- Realm internal bot `feed-bot@<domain>` (R6).

## Not persisted
Feed-link output (memcached, 300 s TTL), preview results, decrypted credentials.
