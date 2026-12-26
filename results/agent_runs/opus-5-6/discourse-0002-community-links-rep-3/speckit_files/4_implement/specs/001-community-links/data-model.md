# Data Model: Community Links

**Feature**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Models are in `DiscourseCommunityLinks`, and tables start with `community_links_`. All have `id` (bigint) and timestamps unless noted. Tables are new, so ordinary indexes are fine. Migrations are made with `bin/rails g plugin_migration … --plugin-name=discourse-community-links`; check foreign-key column types against core tables at that time.

Identifiers sent to partners are random UUIDs (`uid`). Local numeric ids are never accepted as references.

## Relationships

```text
Invitation ──▶ Link ──┬─▶ ApprovedHost
                      ├─▶ CategoryOffer ──▶ Category
                      ├─▶ Bridge ──┬─▶ BridgeSubcategory ──▶ Category
                      │            ├─▶ SharedTopic ──▶ SharedPost ──▶ SharedFlag
                      │            └─▶ BridgeModerator ──▶ RemoteIdentity
                      ├─▶ RemoteIdentity ──▶ User (shadow)
                      ├─▶ LocalPerson ──▶ User
                      ├─▶ AccountConnection ──▶ User, RemoteIdentity
                      ├─▶ MediaCopy ──▶ Upload
                      ├─▶ OutgoingDelivery / IncomingDelivery
                      └─▶ DailyStat
```

## Linking

### Link — `community_links_links`

| Column | Type | Rules |
|--------|------|-------|
| `partner_site_uid` | uuid | Fixed once active; not our own; unique among current links |
| `partner_url` | string(1000) | Normalised origin and base path; fixed; unique among current links; not our own |
| `partner_title`, `partner_logo_upload_id` | string(255), int | Refreshed daily; claims, shown escaped |
| `partner_upload_hosts` | string[] | Refreshed daily; at most 20 |
| `handle` | string(20) | Set by the local admin; `[a-z0-9]+`; unique among all links |
| `local_base_url` | string(1000) | Copied-database guard (R15) |
| `status` | enum | `pending`, `active`, `rekey_required`, `removed` |
| `encrypted_keys` | text, null | Current directional keys and our identity private key |
| `encrypted_previous_keys` | text, null | Both directional keys, only to check and answer requests that were signed before a rotation |
| `previous_keys_expire_at` | datetime, null | Rotation time plus 24 hours |
| `key_version` | integer | Sent with each request |
| `partner_identity_key` | string, null | Pinned Ed25519 public key |
| `not_verified_count` | integer | Rejected signatures in a row; admins are warned at 3 |
| `created_by_id`, `removed_by_id` | int, null | |
| `removed_at`, `removed_by_side` | datetime, enum(`us`,`partner`) | `removed_at` is the "shared until" date |
| `last_sent_at`, `last_received_at` | datetime, null | FR-007 |

Uniqueness uses partial indexes `WHERE status <> 'removed'`, so a partner can be linked again. `handle` is the exception: it names accounts, so it is never used twice.

```text
pending ──both sides confirmed──▶ active ◀──new code accepted── rekey_required
   │                               │  └──────immediate revocation──────▲
   └──cancelled or expired──┐      │ removed by either side
                            ▼      ▼
                           (removed)
```

`removed` is final. Keys are erased when the removal notice is delivered, or after 7 days. `encrypted_*` columns are in `filter_attributes` and never serialised.

### Invitation — `community_links_invitations`

| Column | Type | Rules |
|--------|------|-------|
| `uid` | uuid | Unique |
| `link_id` | bigint, null | Present when re-keying an existing link |
| `direction` | enum | `issued`, `accepting` |
| `partner_url` | string(1000) | As typed by our admin |
| `display_name`, `handle` | string | |
| `encrypted_code_key` | text, null | Derived key only; erased on any final state |
| `encrypted_exchange_state` | text, null | One-time private keys during the handshake |
| `status` | enum | `pending`, `used`, `cancelled`, `expired`, `failed` |
| `error_code` | string, null | Why connecting failed, from the fixed list |
| `expires_at` | datetime | 7 days |
| `created_by_id` | int | |

`community_links_max_links` counts pending issued invitations plus current links. The check runs under a mutex.

### ApprovedHost — `community_links_approved_hosts`

| Column | Type | Rules |
|--------|------|-------|
| `link_id` / `invitation_id` | bigint | Exactly one; moved to the link on activation |
| `host` | string(253) | Exact host, no wildcard; unique per owner |
| `ip_range` | cidr, null | Null while pending; must be private; at most /16 (IPv4) or /48 (IPv6); must not overlap a forbidden range |
| `detected_ips` | inet[] | What the admin was shown |
| `allow_http` | boolean | Default false |
| `status` | enum | `pending`, `approved`, `revoked` |
| `approved_by_id`, `approved_at` | | |

A host that starts resolving outside its range returns to `pending`.

## Bridges

### CategoryOffer — `community_links_category_offers`

`link_id`, `category_id`, `offered_by_id`. Unique on (`link_id`, `category_id`). Required only for restricted categories (FR-013).

### Bridge — `community_links_bridges`

| Column | Type | Rules |
|--------|------|-------|
| `uid` | uuid | Shared by both sites; unique per link |
| `link_id`, `category_id` | bigint, int | |
| `partner_category_uid`, `partner_category_name` | uuid, string | |
| `direction` | enum | Our view: `two_way`, `receive_only`, `send_only` |
| `backfill` | enum | `open_topics` (default), `all_topics` |
| `status` | enum | `proposed`, `offered`, `active`, `declined`, `removed` |
| `terms_version`, `terms_digest` | integer, string | Hash of category pair, direction and backfill |
| `pending_terms` | jsonb, null | Change waiting for the other side |
| `accepted_audience` | jsonb | Our audience at acceptance |
| `partner_audience` | jsonb | Partner's claim, for display |
| `paused_by_us_at`, `paused_by_us_reason` | datetime, enum | `manual`, `audience_changed` |
| `paused_by_partner_at` | datetime, null | |
| `partner_moderator_group_id` | int | Visible to staff only; no owners |
| `proposed_by_id`, `accepted_by_id`, `accepted_at`, `backfilled_at` | | |
| `ended_at` | datetime, null | "Shared until"; only for bridges that had started |

```text
propose:  proposed ──partner accepts same digest──▶ active ──▶ removed
receive:  offered  ──we accept──────────────────▶ active
          proposed/offered ──▶ declined | removed
```

- **Flowing** means: `active`, neither side paused, link `active`, feature on, and `local_base_url` matches. Partner-moderator powers also need `enable_category_group_moderation`; if it is turned off, sharing continues but those powers stop and only admins manage bridges.
- A category may have one current bridge, directly or through a parent. A partial unique index covers the direct case; the accept service checks ancestors and descendants under a mutex.
- Changing terms sets `pending_terms`; existing terms continue until both sides accept the same digest.

### BridgeSubcategory — `community_links_bridge_subcategories`

`bridge_id`, `category_id`, `partner_category_uid`, `created_by_bridge`. Unique on both category columns within a bridge. Rows exist only for covered subcategories.

### BridgeModerator — `community_links_bridge_moderators`

`bridge_id`, `remote_identity_id`, `status` (`active`, `ended`), `blocked_at`, `blocked_by_id`, `last_confirmed_at`. Unique on (`bridge_id`, `remote_identity_id`). A partner message can change `status` only; `blocked_at` always wins. Entries not confirmed for 3 days end.

## Shared content

### SharedTopic — `community_links_shared_topics`

| Column | Type | Rules |
|--------|------|-------|
| `bridge_id`, `topic_id` | bigint, int | One current bridge per topic |
| `uid` | uuid | Created by the home site; unique per bridge |
| `home` | enum | `us`, `partner` |
| `state` | enum | `active`, `suspended` (not shareable now), `ended` |
| `partner_state` | enum | Same values, reported by the partner |
| `version`, `last_home_change_version` | integer | Conflict handling (R4) |
| `order_version` | integer | |
| `partner_topic_url` | string | For the link to the original |
| `ended_at` | datetime, null | "Shared until" for this topic |

### SharedPost — `community_links_shared_posts`

| Column | Type | Rules |
|--------|------|-------|
| `shared_topic_id`, `bridge_id`, `post_id` | | One current bridge per post |
| `uid` | uuid | Created by the author's site; unique per bridge |
| `home` | enum | `us`, `partner` |
| `remote_identity_id` | bigint, null | Author, when home is `partner` |
| `state` | enum | `queued`, `shared`, `withdrawn`, `ended` |
| `withdrawn_by_side` | enum, null | Who deleted or hid it: `us`, `partner`. `us` stays when the partner withdraws it as well |
| `version`, `last_home_change_version` | integer | |
| `text_source` | enum | Who last wrote the text: `us`, `partner` |
| `notifiable_user_ids` | int[] | Resolved from `references` |
| `unresolved_media` | jsonb | Placeholders waiting for files |
| `partner_post_url` | string | |

Rules:

- We create a record when we share something, or when the partner introduces new content. An unknown `uid` **never** creates a record of our topic.
- `state` becomes `shared` immediately before the first attempt, since a lost answer may still mean the partner has it.
- Records remain after a bridge ends (`ended`), for notices and to prevent repeated sharing.
- What `us` removed can be brought back by our members, our staff or a partner moderator of the bridge, not by the partner's author or site.
- When the author of a shared topic is erased and others have replied, the first post and the title are replaced by a note, belong to the system user, and the topic is `ended`.
- Moved posts become `ended` (Q4). `:first_post_moved` updates `post_id` handling, because core makes a new row.

## People

### RemoteIdentity — `community_links_remote_identities`

`link_id`, `remote_uid` (uuid), `user_id` (the shadow, unique), `username`, `name`, `avatar_digest`, `profile_url`, `state` (`active`, `anonymised`, `erased`), `kind` (`person`, `site`). Unique on (`link_id`, `remote_uid`).

### LocalPerson — `community_links_local_people`

`link_id`, `user_id`, `uid` (uuid). Unique on (`link_id`, `user_id`). A different value per link prevents partners from comparing members.

### AccountConnection — `community_links_account_connections`

| Column | Rules |
|--------|-------|
| `link_id`, `user_id`, `remote_identity_id` | One current connection per user and per identity on a link |
| `status` | `active`, `ended`. Suspension is calculated, not stored |
| `connected_at`, `ended_at`, `ended_by` | Only later posts use the connection |

**Author lookup for an incoming post**, in order:

1. Shadow suspended or silenced → refuse.
2. No active connection, or post older than `connected_at` → shadow.
3. Connected account suspended or silenced → refuse.
4. Connected account staff, deactivated, or unable to post in the category → shadow.
5. Otherwise → connected account.

### ConnectionAttempt — `community_links_connection_attempts`

`link_id`, `user_id`, `role` (`starting`, `approving`), `state_digest`, `session_digest`, `code_digest`, `partner_person_uid`, `expires_at` (10 minutes), `used_at`. Only hashes of codes are stored.

Dismissed connection prompts are stored in a user custom field holding link ids.

## Moderation

### SharedFlag — `community_links_shared_flags`

`shared_post_id`, `uid`, `reviewable_id`, `raised_by_side`, `reason` (enum), `status` (`open`, `resolved`), `outcome`, `resolved_by_side`. It has no reporter or note column, so neither can be sent by accident.

## Media

- **MediaCopy — `community_links_media_copies`**: `link_id`, `partner_file_uid`, `sha256`, `upload_id`, `status` (`pending`, `copied`, `failed`), `failure_code`, `attempts`. Unique on (`link_id`, `partner_file_uid`). `register_upload_in_use` protects uploads still referenced.
- **SharedFile — `community_links_shared_files`**: `link_id`, `upload_id`, `uid`, `sha256`. Maps outgoing files without revealing upload ids.

## Deliveries

### OutgoingDelivery — `community_links_outgoing_deliveries`

`link_id`, `bridge_id` (null for link messages), `uid`, `lane`, `type`, `shared_topic_id`, `shared_post_id`, `actor_user_id`, `details` (jsonb without content), `status` (`waiting`, `sending`, `delivered`, `cancelled`, `failed`), `attempts`, `next_attempt_at`, `give_up_at` (7 days), `error_code`, `delivered_at`.

Indexes: (`link_id`, `status`, `next_attempt_at`), (`link_id`, `lane`, `id`) where unfinished.

`background` marks copies made for a new bridge, which are sent after live changes.

### IncomingDelivery — `community_links_incoming_deliveries`

`link_id`, `bridge_id`, `uid`, `lane`, `type`, `payload` (jsonb), `status` (`waiting`, `waiting_for_parent`, `applied`, `refused`, `failed`, `cancelled`), `attempts`, `next_attempt_at`, `waiting_for_uid`, `error_code`, `received_at`, `applied_at`.

- Unique on (`link_id`, `uid`): this is the duplicate check.
- `payload` is erased as soon as the delivery is applied, refused or cancelled. Failed rows keep it so a late parent can still apply them; all rows are deleted 30 days after receipt.
- Error columns hold codes from a fixed list, never exception text, content or keys.

Two more columns help the workers: `introduces_uids` (what a waiting reply may be waiting for) and `changed_at` (for the delay histogram, measured at the receiver).

### DailyStat — `community_links_daily_stats`

`link_id`, `date`, sent, received and failed counts, mirrored posts by connected members and by remote identities, delay histogram. Unique on (`link_id`, `date`).

## Data handling on disable, erase and removal

| Event | Effect |
|-------|--------|
| Feature disabled | No job, route or hook acts. Records stay; waiting rows expire normally |
| Link removed | Keys erased as above; connections and moderators end; topics, posts and files stay |
| Local user anonymised or erased | `person.anonymised` or `person.erased` is queued before the `LocalPerson` row goes |
| Partner reports the same | Shadow is anonymised, or destroyed with its posts, only for content whose home is that partner |
| Category deleted | Bridge removed |
