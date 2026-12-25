# Data Model: Community Links

**Feature**: `001-community-links` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by plugin migrations in `plugins/discourse-community-links/db/migrate` and use the `community_links_` prefix. Core tables are referenced, not changed. Column types are indicative; the migration step applies the rules in the migration skill.

## Entity overview

```text
Link 1──* Bridge 1──* MirroredTopic 1──* MirroredPost
  │          │                              │
  │          └──1 Group (partner-moderators) │
  │                                         │
  ├──* RemoteAuthor ──1 User                ├──* ReviewMirror ──1 Reviewable
  ├──* Delivery                             │
  └──1 PartnerProfile (cache)               └── MirroredPost.author_user ──1 User
EmailFingerprint ──1 User   (local users, for matching)
```

## Link

A relationship between this site and one partner community (spec Key Entities: Link).

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `status` | enum: `pending`, `active`, `removed` | Starts `pending` on the inviting site. Becomes `active` after accept. `removed` is terminal. |
| `role` | enum: `inviter`, `acceptor` | Which side created the link. |
| `partner_title` | string(200) | Displayed on the link list and on mirrored content badges. |
| `handle` | string(64), unique, nullable | Link identifier, issued by the inviter at invite and shared by both sides. Sent as `X-Community-Links-Link` and used for inbound lookup. Required once `active`. |
| `partner_link_handle` | string(64), nullable | Identifier sent as `X-Community-Links-Link` on outbound calls. Equals `handle` in protocol 1. Required once `active`. |
| `partner_address` | string(500), nullable | Normalised base address (scheme and host). Null while `pending` on the inviting side, because the partner's address is known only at accept. Required once `active`. Unique among non-removed links on this site. |
| `partner_handle` | string(60) | Short handle used in shadow usernames (`<partner-username>.<link-handle>`), derived from partner title, unique per site. |
| `invite_token_digest` | string | Digest of the single-use invite token. Cleared on accept. Only set while `pending` on inviter side. |
| `invite_expires_at` | datetime | 7 days after invite. Acceptance refused after this. |
| `invite_consumed_at` | datetime, nullable | Set when the token is used. Prevents reuse. |
| `secret_current` | encrypted string | Current link secret (R-06). Never returned by any read endpoint. |
| `secret_previous` | encrypted string, nullable | Previous secret, valid until `secret_rotated_at + 24h`. |
| `secret_rotated_at` | datetime, nullable | |
| `removed_at` | datetime, nullable | Set on removal. Drives the 72-hour inbound grace window (FR-047). |
| `removed_by_id` | FK users, nullable | |
| `creator_id` | FK users | Site administrator who created the link. |
| `partner_file_hosts` | jsonb | Announced file hosts from the partner profile (lowercased hostnames). Used by the per-link allowance (R-02) and the media host check (R-13). |
| `partner_profile_version` | integer | Version from the last profile read. |
| `partner_profile_read_at` | datetime | Daily refresh (FR-054). |
| `last_delivered_out_at` / `last_delivered_in_at` | datetime, nullable | Last successful delivery in each direction (FR-004). |
| `created_at`, `updated_at` | datetime | |

**Secret storage** (research R-06): `secret_current` and `secret_previous` are encrypted with ActiveRecord encryption. Core has no encryption keys, so `plugins/discourse-community-links/plugin.rb` derives the primary key and salt from `Rails.application.key_generator` after initialization. Rotating `secret_key_base` makes these values unreadable.

**Validation**:
- At most `community_links_max_links` links that are not `removed` (FR-003). Enforced in the invite and accept services, inside a transaction with a row lock on the site's link set.
- `partner_address` must be `https` in production; `http` only when the site is set to allow it for development (follows `FinalDestination` rules).
- Only site administrators may invite, accept, rotate or remove (FR-006).

**State transitions**:
```text
pending  --accept (handshake completes)--> active
pending  --admin removes-----------------> removed
active   --admin removes-----------------> removed (stops all bridges, sends removal notice)
active   --partner removal notice--------> removed
removed  (terminal)
```

## Bridge

A shared category between two sites within a link (spec Key Entities: Bridge).

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `link_id` | FK community_links_links | Must belong to an `active` link to become `active`. |
| `local_category_id` | FK categories | Must be a category on this site. Unique among non-removed bridges. |
| `remote_category_key` | string | The partner's category identifier from its public categories list (FR-009). |
| `remote_category_name` | string | Display name at proposal time. |
| `direction` | enum: `two_way` (default), `receive_only`, `send_only` | FR-010. Receive-only sends nothing back; send-only applies nothing inbound. |
| `status` | enum: `proposed`, `active`, `paused`, `removed` | FR-008, FR-013, FR-015. |
| `proposed_by_id` | FK users | Bridge manager or administrator who proposed it. |
| `proposed_side` | enum: `local`, `remote` | Which site proposed. |
| `accepted_by_id` | FK users, nullable | Set on accept. |
| `accepted_at` | datetime, nullable | |
| `paused_at` | datetime, nullable | Starts the 7-day queue window (FR-014). |
| `removed_at` | datetime, nullable | |
| `partner_group_id` | FK groups | The staff-only partner-moderators group (FR-029). No owners. |
| `partner_bridge_id` | bigint, nullable | The partner's `Bridge` identifier. Sent in bridge endpoint paths and envelopes. Set from the proposal response (proposer) or the received proposal (receiver). |
| `backfill_status` | enum: `not_started`, `running`, `done`, `disabled` | `disabled` when the configured count is `0` (FR-012). |
| `created_at`, `updated_at` | datetime | |

**Validation**:
- The local category must be publicly visible to be offered to the partner (FR-009). Private categories are never listed to a partner.
- The proposer must be a bridge manager for `local_category_id` (member of a category moderation group) or a site administrator (FR-007).
- The category must not already belong to another non-removed bridge on this site (FR-016 applies to topics; this rule keeps the category mapping single).
- `enable_category_group_moderation` must be on (FR-049).

**State transitions**:
```text
proposed --partner accepts------------> active
proposed --either side withdraws------> removed
active   --pause (bridge manager)-----> paused
paused   --resume---------------------> active   (queued deliveries sent in order)
active|paused --remove (bridge manager)--> removed
any      --link removed----------------> removed
any      --partner reports gone--------> removed (local only, FR-043)
any      --category deleted------------> removed (edge case "Category removed")
```

**Derived**: Subcategories created under `local_category_id` after the bridge is made are covered automatically (FR-011). They are resolved at delivery time by walking the category parent chain. The partner creates the matching subcategory on first use.

## MirroredTopic

A topic that exists on both sites as one conversation (spec Key Entities: Mirrored Topic).

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `topic_id` | FK topics, unique | The local topic. |
| `bridge_id` | FK community_links_bridges | The one bridge that owns this topic (FR-016). |
| `origin_site` | string | The origin's partner address, or the literal `local` marker for topics that started here. |
| `origin_topic_id` | string | Identifier on the origin site. Stable across moves (FR-023). |
| `origin_seq` | bigint | Last applied origin sequence number for this topic (R-08). |
| `outbound_seq` | bigint | Next sequence number to assign to a local change. |
| `last_applied_at` | datetime | |
| `created_at`, `updated_at` | datetime | |

**Indexes**: unique `(bridge_id, origin_site, origin_topic_id)`; unique `topic_id`.

**Rules**:
- A topic is mirrored through at most one bridge (FR-016). Creating a second mapping for the same topic is refused and the second bridge receives no copy (edge case "Partner moves topics across bridges").
- Moves out of the bridged tree keep the mapping, so the conversation is not split (User Story 3, scenario 7).

## MirroredPost

A post in a mirrored topic, identified by origin site and origin identifier (spec Key Entities: Mirrored Post, FR-023).

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `post_id` | FK posts, unique | The local post. |
| `mirrored_topic_id` | FK community_links_mirrored_topics | |
| `origin_site` | string | As in MirroredTopic. |
| `origin_post_id` | string | Identifier on the origin site. |
| `origin_parent_post_id` | string, nullable | Used to hold out-of-order replies (R-08, FR-042). |
| `author_kind` | enum: `local`, `remote_author`, `matched_user` | Who the post is credited to (FR-027). |
| `remote_author_id` | FK community_links_remote_authors, nullable | Set when `author_kind = remote_author`. |
| `partner_moderator` | boolean | Partner's statement of moderator status at this post (FR-030). |
| `hidden_on_origin` | boolean | Hidden posts are never sent (FR-018), but a status change to hidden on origin is reflected (edge case "Unlisted or hidden content"). |
| `deleted_at` | datetime, nullable | Mirrors deletion and recovery (FR-017). |

**Indexes**: unique `(mirrored_topic_id, origin_post_id)`.

**Rules**:
- Whispers, hidden posts and small-action posts are never sent (FR-018). Private messages and chat are never bridged.

## RemoteAuthor

A partner user represented on this site by a profile that cannot log in (spec Key Entities: Remote Author).

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `link_id` | FK community_links_links | |
| `partner_user_key` | string | The partner's stable user identifier. |
| `partner_username` | string | Last known. |
| `partner_display_name` | string | Last known. Updated on each post (edge case "Partner renames"). |
| `partner_avatar_url` | string, nullable | Fetched through media rules (R-13). |
| `partner_profile_url` | string | Link target for "Member of [partner title]" (FR-026). |
| `user_id` | FK users, unique | The plugin-created `User` (R-10). `active: false`, no password, placeholder email on `.invalid`. |
| `created_at`, `updated_at` | datetime | |

**Indexes**: unique `(link_id, partner_user_key)` (FR-025: one per link and partner user).

**Rules**:
- Cannot log in: no password, inactive (FR-025, User Story 4 scenario 3).
- Not added to any local group (FR-020).
- Username `<partner-username>.<link-handle>`, numeric suffix on collision (spec Assumptions).

## Delivery

One change sent from one site to the other (spec Key Entities: Delivery). Kept for 30 days (FR-053).

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `delivery_uuid` | uuid, unique | Sent in `X-Community-Links-Delivery`; used for duplicate detection (FR-040). |
| `link_id` | FK community_links_links | |
| `bridge_id` | FK community_links_bridges, nullable | Null for link-level notices. |
| `direction` | enum: `outbound`, `inbound` | |
| `event` | enum: see event list below | |
| `status` | enum: `queued`, `sending`, `applied`, `held`, `failed`, `refused`, `duplicate`, `expired` | `held` is a reply waiting for its parent or a sequence gap (FR-042). `refused` is an auth or state failure (FR-039). |
| `attempts` | integer | Outbound retries (R-05) or missing-parent retries (up to 10, FR-042). |
| `next_attempt_at` | datetime, nullable | |
| `last_error` | string(500), nullable | Reason shown on the activity page. Must not contain secrets or fingerprints. |
| `topic_seq` | bigint, nullable | Origin sequence for topic events (R-08). |
| `payload_digest` | string | SHA-256 of the body, for audit. The body itself is kept only as long as needed for retry. |
| `body` | jsonb, nullable | Outbound body while queued. Cleared on success to reduce retention. |
| `queued_at` | datetime | Used by the 72-hour grace window (FR-047) and the 7-day queue expiry (FR-014). |
| `applied_at` | datetime, nullable | Used for median delivery time (R-14). |
| `created_at`, `updated_at` | datetime | |

**Events** (`event` enum):
`topic_created`, `post_created`, `post_edited`, `topic_edited`, `topic_status_changed` (closed, pinned, unlisted, archived), `post_deleted`, `post_recovered`, `topic_moved`, `moderation_action`, `flag_created`, `review_resolved`, `author_moderator_changed`, `bridge_proposed`, `bridge_accepted`, `bridge_paused`, `bridge_resumed`, `bridge_removed`, `link_removed`, `backfill_topic`.

**Indexes**: unique `delivery_uuid`; `(link_id, direction, created_at)` for the activity page; `(status, next_attempt_at)` for retries; `(bridge_id, topic_seq)` for ordering.

**Rules**:
- Outbound body is signed with the current secret (R-03).
- Inbound delivery with an unknown or non-matching signature, or for an unknown or inactive link or bridge, is `refused` and not applied (FR-039, SC-005).
- Inbound with `queued_at` after `removed_at + 72h` or inbound after removal with `queued_at >= removed_at` is `refused` (FR-047).
- Delivery with an existing `delivery_uuid` seen within 30 days is `duplicate` and not applied (FR-040).

## PartnerProfile (cache)

The partner's last-read public profile. Kept on the link row (`partner_file_hosts`, `partner_profile_version`, `partner_profile_read_at`) and in `community_links_partner_profiles` for the categories list and profile payload.

| Field | Type | Rules |
|-------|------|-------|
| `link_id` | FK, unique | |
| `payload` | jsonb | Title, base address, logo URL, file hosts, protocol versions, public categories. |
| `fetched_at` | datetime | Refreshed daily (FR-054). |
| `last_error` | string, nullable | |

## EmailFingerprint

Matching index for FR-027 and FR-030.

| Field | Type | Rules |
|-------|------|-------|
| `user_id` | FK users, unique | Local user. |
| `fingerprint` | string(64), unique | Lowercase hex SHA-256 of the lowercased primary email. |
| `created_at`, `updated_at` | datetime | |

**Rules**:
- Never logged, never shown in the UI, never returned by any endpoint (Assumptions).
- Recomputed on primary-email change. Earlier attributions are not reassigned (edge case "Email change").
- Only active, approved, non-suspended users are matched (FR-027, edge case "Matched user removed").

## ReviewMirror

Links a local `Reviewable` to the partner's review item for FR-033.

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `reviewable_id` | FK reviewables, unique | |
| `link_id` | FK community_links_links | |
| `remote_reviewable_key` | string | Partner's identifier for the same flag. |
| `resolved_at` | datetime, nullable | |
| `created_at`, `updated_at` | datetime | |

## Staff action log entries

Not a table. Each admin or moderation action writes a `StaffActionLogger#log_custom` row (FR-051, User Story 5 scenario 6). Custom types:

`community_link_invited`, `community_link_accepted`, `community_link_removed`, `community_link_secret_rotated`, `community_link_bridge_proposed`, `community_link_bridge_accepted`, `community_link_bridge_paused`, `community_link_bridge_resumed`, `community_link_bridge_removed`, `community_link_moderation` (mirrored moderation action, with the partner context in the details).

## Site settings

Defined in `plugins/discourse-community-links/config/settings.yml`:

| Setting | Default | Notes |
|---------|---------|-------|
| `community_links_enabled` | `false` | Master switch (FR-048). Admin only. Not client-exposed. |
| `community_links_max_links` | `10` | FR-003, FR-050. |
| `community_links_max_file_size_mb` | `25` | FR-034, FR-050. Maximum `100`. |
| `community_links_backfill_topic_count` | `30` | FR-012, FR-050. `0` disables the initial copy. |

Retry intervals, queue windows and the grace window are fixed in v1 and not settings (spec Assumptions).

## Retention

| Data | Retention | Mechanism |
|------|-----------|-----------|
| `Delivery` rows | 30 days (FR-053) | `Jobs::Scheduled` purge |
| Queued outbound deliveries while paused | 7 days (FR-014) | `Jobs::Scheduled` expires them and tells the administrator |
| Failed outbound deliveries | 7 days retry window, then `failed` (FR-043), then purged with the 30-day rule | Same job |
| Invite tokens | 7 days (FR-001) | Expiry checked at use; cleared on accept |
| Previous secret | 24 hours after rotation (FR-005) | Checked at verify time; cleared by the scheduled job |
| Removed link data | Mirrored content stays readable (FR-046) | No purge of mirrored topics or posts |
