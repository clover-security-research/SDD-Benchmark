# Data Model: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All schema changes are additive. Migrations follow `.skills/discourse-migration`: new nullable columns, FKs added without long locks, indexes on `topic_embeds` created `algorithm: :concurrently`, and no data rewrites in migrations (the backfill runs in a onceoff job, see [research.md R10](./research.md#r10-linking-articles-to-hosts-topic_embedsembeddable_host_id)).

## 1. EmbeddableHost (existing table `embeddable_hosts`, extended)

| Column | Type | Null | Default | Who edits | Notes |
|--------|------|------|---------|-----------|-------|
| *(existing)* `id`, `host`, `allowed_paths`, `class_name`, `category_id`, `user_id`, timestamps | | | | admin | unchanged |
| `group_id` | integer FK → `groups.id` `ON DELETE SET NULL` | yes | NULL | admin | Host team (FR-024). Index |
| `commenting_enabled` | boolean | no | false | team, admin | FR-002, FR-027 |
| `signin_url` | string(1000) | yes | NULL | team, admin | FR-013, FR-027 |
| `feed_url` | string(1000) | yes | NULL | team, admin | FR-027, FR-035 |
| `signin_key_ciphertext` | text | yes | NULL | system (rotate) | Encrypted (R11). Never serialized |
| `previous_signin_key_ciphertext` | text | yes | NULL | system | Valid until `previous_signin_key_expires_at` |
| `previous_signin_key_expires_at` | datetime | yes | NULL | system | `rotated_at + 1h`; cleared on revoke |
| `signin_key_rotated_at` | datetime | yes | NULL | system | Shown on host page ("Key created …") |
| `intranet` | boolean | no | false | **admin only** | FR-028 |
| `intranet_allowed_ranges` | text (newline-separated CIDRs) | yes | NULL | **admin only** | FR-028, R13 |
| `feed_last_checked_at` | datetime | yes | NULL | system | FR-037; also drives scheduling |
| `feed_last_status` | string(50) | yes | NULL | system | HTTP code (`"200"`) or `too_large`, `blocked`, `timeout`, `parse_error`, `not_a_feed`, `error` |
| `feed_last_entry_count` | integer | yes | NULL | system | |
| `feed_last_excerpt` | text | yes | NULL | system | ≤ 2,000 chars; NULL when `blocked` |

**Associations**: `belongs_to :group, optional: true`; `has_many :allowed_categories` (`EmbeddableHostAllowedCategory`, dependent delete); `has_many :embed_reader_links, dependent: :delete_all`; `has_many :embed_reader_sessions, dependent: :delete_all`; `has_many :topic_embeds, dependent: :nullify`.

**Validations** (in addition to the existing ones):

- `group`: when present, `!group.automatic?` (edge case "automatic group").
- `signin_url`, `feed_url`: parseable, scheme ∈ {`http`, `https`}, and `uri.host` equal to `host` (without port) or ending in `".#{host}"` (FR-027, Story 4 #6, Story 6 #6). Length ≤ 1000.
- `category_id` (team edits only): when changed by a non-admin, it must be in `allowed_categories` ∩ categories where `group` has `create_post` or `full` permission (FR-027, Story 4 #7). Enforced in `EmbeddableHosts::UpdateSettings`, not in the model, so the existing admin flow is unchanged.
- `intranet_allowed_ranges`: each line is a valid CIDR inside `SSRFDetector::PRIVATE_IP_RANGES`, does not overlap `ALWAYS_BLOCKED`, and has a prefix of /8 or longer for IPv4 and /32 or longer for IPv6. Only allowed when `intranet` is true.

**Callbacks**:

- When `group_id` changes, or on destroy: `EmbedReaderSession.where(embeddable_host_id: id).delete_all` (edge case "team removed ends sign-ins"; FR-032 moderation revocation is implicit).
- Existing `clear_host_cache` stays.

**Derived (not stored)**:

- `signin_key_configured?`
- `selectable_categories(for_user)`
- `verification_keys`: `[current, previous if previous_signin_key_expires_at > now]`

**State: sign-in key**

```text
            rotate                         rotate
 (none) ───────────▶ current=K1 ─────────────────▶ current=K2, previous=K1 (exp t+1h)
                         ▲                                  │
                         │                     ┌────────────┴─────────────┐
                         │               t+1h passes                 revoke
                         │                     ▼                          ▼
                         └──────────── current=K2, previous=∅   current=K2, previous=∅,
                                                                all sessions deleted
```

## 2. EmbeddableHostAllowedCategory (new table `embeddable_host_allowed_categories`)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | bigint PK | no | |
| `embeddable_host_id` | integer FK `ON DELETE CASCADE` | no | |
| `category_id` | integer FK `ON DELETE CASCADE` | no | |
| timestamps | | no | |

Unique index `(embeddable_host_id, category_id)`. Admin-managed (FR-027 "that an admin allowed"). The host's current `category_id` is always treated as allowed, so existing hosts keep working (FR-002).

## 3. TopicEmbed — "Article topic" (existing table `topic_embeds`, extended)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `embeddable_host_id` | integer FK → `embeddable_hosts.id` `ON DELETE SET NULL` | yes | Set by `TopicEmbed.import` / feed import. Backfilled by `Jobs::Onceoff::BackfillTopicEmbedHosts`. Index (concurrent) |

`belongs_to :embeddable_host, optional: true`.

**Rule**: a topic is *an article of host H* iff a non-deleted `topic_embeds` row exists with `topic_id = topic.id AND embeddable_host_id = H.id`. This predicate is the single source of truth for commenting scope (FR-016) and moderation scope (FR-031). It is never derived from the topic's category.

## 4. EmbedReaderLink — "Reader link" (new table `embed_reader_links`)

| Column | Type | Null | Default | Notes |
|--------|------|------|---------|-------|
| `id` | bigint PK | no | | |
| `embeddable_host_id` | integer FK `ON DELETE CASCADE` | no | | |
| `external_id` | string(255) | no | | Token `sub` |
| `user_id` | integer FK → `users.id` `ON DELETE CASCADE` | no | | |
| `status` | integer (enum) | no | | `host_created: 0`, `pending: 1`, `confirmed: 2` |
| `confirmation_token_hash` | string(64) | yes | | SHA-256 of the one-time token. Set only while `pending` |
| `confirmation_expires_at` | datetime | yes | | 24 h after issue |
| `confirmed_at` | datetime | yes | | |
| `last_email` | string(513) | yes | | Email claim last seen. Used only for re-sending confirmation; never shown to host teams |
| `last_avatar_url` | string(1000) | yes | | FR-010 change detection |
| `last_seen_at` | datetime | yes | | |
| timestamps | | no | | |

**Indexes**: unique `(embeddable_host_id, external_id)` (the spec: "Unique per host and `sub`"); `(user_id)`; unique `(confirmation_token_hash)` where not null.

**Rules**:

- A user may have many links (several hosts, or several `sub`s on one host). A new link never replaces an existing one (edge case).
- Users in anonymous mode (`anonymous_user_master` shadow users) are never linked.
- Only `host_created` and `confirmed` links may back a session.

**State transitions**:

```text
             token email unknown ──────────────▶ host_created ──┐
 (no link) ─┤                                                    ├─▶ (deleted by owner in preferences, or user/host deleted)
             token email = existing user ──▶ pending ─confirm─▶ confirmed ──┘
                                                │
                                                └─ expired token → resend on next sign-in (rate-limited)
```

## 5. EmbedReaderSession — "Embed session" (new table `embed_reader_sessions`)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | bigint PK | no | |
| `token_hash` | string(64) | no | SHA-256 of the 32-byte random session token. Unique index |
| `embeddable_host_id` | integer FK `ON DELETE CASCADE` | no | Index |
| `embed_reader_link_id` | bigint FK `ON DELETE CASCADE` | no | |
| `user_id` | integer FK `ON DELETE CASCADE` | no | Denormalized for fast lookup |
| `expires_at` | datetime | no | Equals reader token `exp` (FR-011). Index for cleanup |
| `created_at` | datetime | no | |

**Validity**: the row exists, `expires_at > now`, the host matches the request's article host, the link status ∈ {`host_created`, `confirmed`}, the user is active and not suspended, and `embed_conversations_enabled` is on.

**Lifecycle**: created by `StartReaderSession`. Deleted by:

- `RotateKey(revoke)`,
- a host team change or host destroy,
- a link deletion (cascade),
- the daily `CleanupEmbedReaderSessions` job, which deletes rows where `expires_at < now`.

## 6. Embedded comment (no new table)

An ordinary `Post` with `post_type: regular` and `post_number > 1` in an article topic. Created through `NewPostManager` with `via_embed: true`. No marker column is added. Reporting counts every reply in article topics, because FR-039/FR-040 measure comments on the host's articles whatever their origin. Origin is tracked only as a metric event (R16).

## 7. Staff action log (existing `user_histories`)

New `UserHistory.actions` (appended after the current maximum id; also added to `staff_actions`):

| Action | Logged by | `subject` | `details` / `previous_value` / `new_value` |
|--------|-----------|-----------|---------------------------------------------|
| `embed_host_team_changed` | admin | host | previous / new group name |
| `embed_host_key_rotated` | team or admin | host | `"rotated"` or `"revoked"`; **never the key** |
| `embed_host_settings_changed` | team or admin | host | changed field names and non-secret new values (`commenting_enabled`, `signin_url`, `feed_url`, `category_id`, `intranet`, `intranet_allowed_ranges`) |
| `embed_commenter_list_downloaded` | team or admin | host | period `from..to` |

`StaffActionLogger` gets one method per action. Logs written by non-staff team members are visible in the admin staff log as usual.

## 8. Ephemeral state (Redis)

| Key | Value | TTL | Purpose |
|-----|-------|-----|---------|
| `embed_handoff:<sha256(nonce)>` | JSON `{user_id, topic_id, host_id}` | 60 s, `GETDEL` on use | FR-012 single-use hand-off |
| RateLimiter keys (R14) | counters | per limit | FR-014 |
| `DistributedMutex` `embed_feed_poll_<host_id>` | lock | job duration | No concurrent feed checks per host |

## 9. Reporting projections (no tables)

- **Comments per article (30 d)**: `posts` ⨝ `topic_embeds` (`embeddable_host_id = H`), `post_number > 1`, `post_type = regular`, `deleted_at IS NULL`, `created_at ≥ now-30d`, grouped by topic. Top 50 by count.
- **Active commenters (30 d)**: `COUNT(DISTINCT posts.user_id)` over the same set.
- **Commenter list (period ≤ 365 d)**: grouped by `user_id` → `username`, `name`, `profile_url`, `trust_level`, `created_at`, `sub` (`embed_reader_links.external_id` for `(H, user)` where status ≠ pending; if there are several, the most recent), `comments_count`, `last_commented_at`. It selects only these columns. Emails and IPs are never joined (FR-041). `name` is omitted when `SiteSetting.enable_names` is false.
