# Data Model: Channel Feeds

## ChannelFeed (`zerver_channelfeed`)
| Field | Type | Notes |
|---|---|---|
| id | AutoField | |
| realm | FK Realm (CASCADE) | indexed |
| name | CharField(100) | default = feed title |
| url | TextField | http/https only; updated on 301/308 |
| channel | FK Stream (CASCADE) | |
| topic_template | CharField(60) | blank → feed title; `{feed}`, `{author}` |
| interval_minutes | PositiveSmallInteger | choices 5, 15, 30, 60; default 15 |
| auth_type | SmallInteger | 0 none, 1 basic, 2 header |
| auth_identifier | CharField(200), null | Basic username or header name (non-secret) |
| auth_secret_encrypted | BinaryField, null | Fernet; write-only, never serialized |
| on_company_network | Boolean | admin-only to change |
| creator | FK UserProfile (SET_NULL, null) | display only; no behavioral coupling |
| paused | Boolean | |
| pause_reason | SmallInteger, null | user, failures_7_days, channel_unavailable, needs_credentials, not_configured |
| etag, last_modified | Text, null | conditional-request validators |
| last_fetch_time | DateTime, null | |
| last_fetch_status | CharField, null | HTTP status or error category (safe for members) |
| last_fetch_detail | Text, null | full excerpt; admin-only for company-network feeds (FR-026) |
| consecutive_failures | PositiveInteger | reset on success |
| first_failure_time | DateTime, null | for the 7-day pause rule |
| failure_notice_message_id | BigInteger, null | the single notice, edited on pause |
| next_fetch_time | DateTime | indexed with `paused`; jittered |
| date_created | DateTime | |

Constraints/indexes: index `(paused, next_fetch_time)`; index `(realm, channel)`.

**State transitions**: active → (3 failures) active + notice → (7 days failing) paused(failures_7_days); any → paused(user) ↔ active; success resets `consecutive_failures`, `first_failure_time`; imported-with-auth → paused(needs_credentials) until a secret is set.

## ChannelFeedItem (`zerver_channelfeeditem`)
| Field | Type | Notes |
|---|---|---|
| feed | FK ChannelFeed (CASCADE) | |
| item_hash | CharField(64) | SHA-256 hex of id/guid or link |
| message_id | BigInteger, null | posted message; null for items recorded but not posted |
| date_seen | DateTime | |

Unique `(feed, item_hash)` — the dedupe guarantee (FR-014).

## Realm / UserProfile additions
- `Realm.can_add_feeds_group` → FK UserGroup (default Members system group).
- `UserProfile.feed_link_secret` → CharField(64), unique, unguessable; regenerated on reset; also generated for existing users in the migration (batched).

## Derived/transient
- **Feed Link**: not stored; `(user_id, signature, view)` verified statelessly.
- **Cached rendering**: cache entries only (D10).
