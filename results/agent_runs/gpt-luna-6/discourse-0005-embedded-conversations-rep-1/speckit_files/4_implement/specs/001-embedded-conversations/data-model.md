# Data Model: Embedded Conversations

This design extends the existing `EmbeddableHost` and `TopicEmbed` records. Existing Discourse `User`, `Group`, `Category`, `Topic`, and `Post` remain authoritative; no separate comment model is introduced.

## EmbeddableHost (existing model, extended)

One registered publisher host or section. Keep existing host/path matching, category, import user, tags, and cache invalidation behavior.

| Field | Type / relationship | Rules and purpose |
|---|---|---|
| `team_group_id` | nullable FK to `groups` | At most one group per host; a group may be assigned to multiple hosts. Changes are administrator-only. |
| `commenting_enabled` | boolean | Defaults false. A write request checks the current value, even if the reader already loaded the composer. |
| `signin_url` | nullable URL | Host's sign-in destination. Validate against the registered host origin/path policy to prevent open redirects. |
| `current_signin_key` | encrypted secret | Randomly generated; shown only in the create/rotate response and never serialized or logged afterward. |
| `previous_signin_key` | encrypted secret, nullable | Accepted only through `previous_signin_key_expires_at`; overwritten on the next rotation. |
| `previous_signin_key_expires_at` | datetime, nullable | Exactly one hour after rotation. |
| `feed_url` | nullable URL | RSS, Atom, or sitemap endpoint. Scheme and destination validation applies on every fetch/redirect. |
| `intranet_enabled` | boolean | Defaults false. Permits private-network access only for this host's configured feed and matching article origins. |
| `last_feed_checked_at` | datetime, nullable | Latest poll time. |
| `last_feed_status` | enum/string, nullable | Bounded status such as success, invalid, oversized, or fetch/parse failure. |
| `last_feed_entry_count` | integer, nullable | Number of feed entries examined/processed for the last check. |
| `last_feed_response_excerpt` | text, nullable | Sanitized/escaped on display; at most 2,000 characters, never an unbounded feed body. |

**Validation and indexes**: Validate a selected category and feed/sign-in destination; ensure encrypted key values are not returned in normal host serializers. Index `team_group_id` and due-feed lookup fields as needed. Existing host/category associations remain intact.

**State transitions**:

- New host: commenting false; no key/feed/team required to preserve existing embed behavior.
- Key rotation: new current key is generated and returned once; prior current key moves to previous with a one-hour deadline; established Discourse runtime sessions are independent of host keys.
- Team/category update: authorization and moderation scopes derive from the current assignment; recomputation must preserve access needed by another host.
- Feed poll: update latest result fields atomically after each bounded attempt; failed checks do not import malformed or out-of-host entries.

## HostReaderIdentity (new)

Stable identity link between a host-issued reader and one Discourse user.

| Field | Type / relationship | Rules and purpose |
|---|---|---|
| `embeddable_host_id` | FK to `embeddable_hosts` | Host scope for the external identity. |
| `external_id` | string | Required stable host subject; never used to find identities at another host. |
| `user_id` | FK to `users` | Forum account that owns posts and public profile. |
| timestamps | datetime | Link creation and maintenance. |

**Constraints**: Unique index on `(embeddable_host_id, external_id)`. Create/link under a transaction so concurrent first assertions cannot attach the same subject to different users. Email matching applies only on first link; a later changed email cannot move this association. Email is not copied into host-facing views or exports.

## Reader assertion and EmbedSession (signed, transient values)

The reader assertion is supplied by the host and verified at exchange time; it is not persisted. Required claims and key-rotation behavior are defined in [contracts/reader-assertion.md](contracts/reader-assertion.md).

The exchange returns a Discourse-signed bearer token scoped to one host, linked user, and allowed embed actions. It is held in iframe memory, never in a URL or shared cache. Its expiry cannot exceed the host assertion expiry. Each request resolves the current linked user and current host/category/commenting permissions before acting. A one-time top-level login handoff code is stored briefly in the existing shared cache and deleted on use.

## ArticleConversation (existing `TopicEmbed` + `Topic`)

`TopicEmbed` associates a normalized article URL with a forum `Topic` and imported first post. The topic's category remains the authority for reader visibility; `TopicView` and Guardian re-evaluate access on every request. An article belongs to a host only when its canonical link matches the host's configured URL policy. Feed imports create or update this mapping through the existing import path.

## EmbeddedComment (existing `Post`)

Each comment is a normal reply `Post` in the article topic. The user is the linked `HostReaderIdentity.user`; normal post checks, rate limits, ownership rules, revision behavior, deletion, and moderation records apply. Host-specific Guardian policy additionally constrains embed writes and team moderation to topics belonging to the associated host.

## FeedCheckResult (latest result on `EmbeddableHost`)

Only the latest result is required by the host screen. The recorded status includes checked time, result, entry count, and a bounded response excerpt. Feed parsing rejects a response above 5 MB and imports no more than 100 new entries per check. RSS/Atom and sitemap are supported; initial setup does not traverse older pages.

## HostReaderActivity (new bounded activity record or daily aggregate)

Supports FR-027 without collecting IP addresses or email addresses.

| Field | Type / relationship | Rules and purpose |
|---|---|---|
| `embeddable_host_id` | FK to `embeddable_hosts` | Host boundary for every activity row. |
| `topic_id` | FK to `topics` | Article conversation viewed/opened. |
| `user_id` | FK to `users` | Signed-in reader; no anonymous identity is persisted. |
| `event_type` | enum | `signed_in_embed_view` or `full_discussion_open`. |
| `activity_date` / timestamp | date or datetime | Used for the rolling 30-day window and retention. |

Deduplicate the same user/topic/event within a reporting day, index by host and date, and expire detailed activity after 30 days. The activity view counts distinct signed-in users and distinct users in that set who opened the full discussion. If implementation uses a daily aggregate instead, it must preserve that distinct-user ratio semantics.

## CommenterReport (derived CSV)

No separate report table is needed. Query posts for host-mapped topics during the selected period and emit one row per commenter. The serializer allowlist is public profile fields (for example username, display name, avatar URL), comment count, and last comment time. Never include email, IP, authentication claims, stable external ID, or signing material. Record the download in the existing user action history.

## Host management and moderation history

Use the existing user history / staff action logging mechanism for team assignment, key rotation, setting changes, and CSV downloads. Log the actor, host, action, and non-secret changed values. Moderation continues to use standard moderation history and attribution; audit records never contain signing keys or reader contact data.
