# Data Model: Embedded Conversations

This design extends existing Discourse models and adds host-scoped identity, feed status and engagement records. Field names below are proposed implementation names; migrations should follow the repository's additive migration and index conventions.

## Existing Entities

### EmbeddableHost

**Current model**: `EmbeddableHost` (`app/models/embeddable_host.rb`), with host, allowed paths, category, optional topic-creation user and tags.

**Proposed fields**:

| Field | Type | Validation / behavior |
|---|---|---|
| `team_group_id` | foreign key, nullable | At most one host team; referenced group can manage multiple hosts. Only admins can change it. |
| `comments_enabled` | boolean | Defaults false, including for existing hosts. |
| `signin_url` | string, nullable | HTTPS URL on the registered host origin; reject malformed or off-origin destinations. |
| `feed_url` | string, nullable | HTTPS feed/sitemap URL within configured host scope. |
| `allow_private_network` | boolean | Defaults false; enables only the explicit, scoped intranet fetch path. |
| `current_signing_key` | encrypted text, nullable | Decrypted only by the verifier; raw secret is returned only at create/rotation time. |
| `previous_signing_key` | encrypted text, nullable | Accepted only until `previous_signing_key_expires_at`. |
| `previous_signing_key_expires_at` | datetime, nullable | Set to rotation time + one hour. |

`category_id` remains the destination category for new article topics. Validate a selected category against the host team's topic-creation permission. Host deletion removes the team assignment and its host-scoped access; topic retention follows existing topic/embed deletion policy.

### TopicEmbed and Topic

`TopicEmbed` already stores the canonical article URL and imported article metadata. Add a nullable `embeddable_host_id` foreign key and association for explicit host ownership of feed-created/imported discussions. Keep `embed_url` uniqueness and existing lookup behavior. Backfill associations only where `EmbeddableHost.record_for_url(embed_url)` yields one unambiguous host. An unassociated legacy embed retains its current behavior and receives no team moderation scope.

Posts remain regular `Post` records attached to the associated topic. Comments use ordinary post validation, editing/deletion rules and moderation history. Host ownership is derived through `topic.topic_embed.embeddable_host_id`, not the category.

## New Entities

### EmbeddableHostReader

One stable host reader identity linked to one forum user.

| Field | Type | Validation / behavior |
|---|---|---|
| `embeddable_host_id` | foreign key | Required. |
| `external_id` | string | Required, bounded length, unique within a host. Stable opaque host-side reader identifier. |
| `user_id` | foreign key | Required; linked forum account. Multiple host identities may resolve to the same forum user where the host's identity system permits it. |
| `last_authenticated_at` | datetime | Updated on successful host credential exchange. |
| `avatar_url_digest` | string, nullable | Optional change detector; no raw contact or network information. |

**Indexes**: unique `(embeddable_host_id, external_id)`; index `user_id` and `(embeddable_host_id, user_id)` for reporting. Do not store credential email or IP in this record. The identity service matches only a verified credential email, then persists the stable host ID-to-user link. Account creation/linking is idempotent and serialized for concurrent first use.

### EmbeddableHostFeedCheck

Latest feed-check outcome for one host, updated in place by the scheduled checker.

| Field | Type | Validation / behavior |
|---|---|---|
| `embeddable_host_id` | foreign key | Required, unique; one latest result per host. |
| `checked_at` | datetime | Set when a check completes. |
| `status` | enum/string | `success`, `unavailable`, `invalid`, `oversized`, `entry_limit`, or `fetch_rejected`. |
| `entry_count` | integer | Non-negative and no more than 100 processed entries. |
| `excerpt` | text | Sanitized diagnostic excerpt, maximum 2,000 characters; never include fetched secrets or full response bodies. |
| `details` | JSON | Bounded structured outcome fields for status UI; no credentials or private response headers. |

Feed results are diagnostic data; a failed check does not change existing topic visibility or availability.

### EmbeddableHostDailyReader

De-duplicated engagement record for the rolling 30-day signed-in and continuation metrics.

| Field | Type | Validation / behavior |
|---|---|---|
| `embeddable_host_id` | foreign key | Required. |
| `day` | date | UTC day used for deterministic rollups. |
| `reader_digest` | string | Keyed digest of the host ID and external reader ID; no raw reader ID. |
| `continued_at` | datetime, nullable | First successful top-level full-discussion handoff that day. |

**Indexes**: unique `(embeddable_host_id, day, reader_digest)` and host/day. Keep only the recent 30 days required by the metric. Count unique signed-in readers and readers who continued from these records; do not store IP addresses or raw view events.

## Existing Related Entities

### Host team

An existing `Group`, referenced from `EmbeddableHost.team_group_id`. Membership and ownership continue through normal group management. Host management authorization checks current group membership at request time.

### Commenter report

Generated on demand from `EmbeddableHostReader`, `Post`, `Topic`, `TopicEmbed` and `User` for a requested period. One CSV row per host reader identity with comment count, last-commented date, public profile details, and the host's stable external ID. Explicitly select permitted columns; exclude email, IP address, credential values and private profile fields. The download action is logged to `UserHistory`.

## Site Settings

Add settings under the embedding area in `config/site_settings.yml`:

| Proposed setting | Default | Validation / behavior |
|---|---:|---|
| `embedded_conversations_enabled` | `false` | Master gate for the new identity, comment, team and feed behavior. |
| `embedded_conversations_token_max_age_hours` | `24` | Integer from 1 through 168 hours. |
| `embedded_conversations_min_trust_level` | lowest trust level | Comment minimum; use the existing trust-level setting type and validation. |
| `embedded_conversations_feed_polling_interval_minutes` | `15` | Integer with a 5-minute minimum; schedules configured host feeds. |

The host's `comments_enabled` and `allow_private_network` remain per-host values. No feature-specific setting should expose signing keys to the client.

## Relationships

```text
Group 1 ───── * EmbeddableHost 1 ───── * EmbeddableHostReader * ───── 1 User
                         │
                         ├──── 1 EmbeddableHostFeedCheck
                         ├──── * EmbeddableHostDailyReader
                         └──── * TopicEmbed 1 ───── 1 Topic 1 ───── * Post
```

## State and Validation Rules

- **Feature disabled**: New identity exchange, host self-service, host moderation and comments are unavailable. Existing read-only embeds keep their current route and rendering behavior.
- **Host signing keys**: Initial generation stores the encrypted current key and reveals the plaintext once. Rotation moves current to previous, sets one-hour expiry, generates a new current key and logs the action without either secret. Existing exchanged embed credentials expire at their originally issued expiry.
- **Host reader identity**: `unseen → linked` when a valid host credential resolves to an existing verified-email account or creates an account. Invalid, expired, wrong-audience, wrong-host or unverified-email credentials resolve as visitor and do not create or sign in a user.
- **Avatar refresh**: On successful identity use, compare the supplied avatar URL with the last seen digest. Queue a safe avatar refresh when changed; never fetch an arbitrary URL synchronously in the request.
- **Discussion read access**: A reader can receive post content only when the normal Guardian allows topic visibility. Otherwise the response contains only comment count and the members-only teaser.
- **Comment eligibility**: Requires feature enabled, host comments enabled, valid reader identity, topic association to that host, category read access, and the configured minimum trust level. Creation/edit/delete still pass standard post validations and age/ownership rules.
- **Moderation eligibility**: A team member may act only on reviewables/posts whose topic is explicitly associated with a host assigned to their group. Staff retain existing access. Category membership alone grants no host-team moderation rights.
- **Feed processing**: A check is bounded to 5 MB and 100 new entries. Each URL/redirect is checked against host scope and the network policy before article retrieval. Results update the host's latest check record; only validated entries are imported.
