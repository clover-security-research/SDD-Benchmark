# Data Model: Community Links

All tables live in the plugin and are prefixed `community_links_`. Timestamps (`created_at`, `updated_at`) are on every table. Foreign keys are indexed. See [research.md](./research.md) for the reasoning behind identity and secret handling.

## links (`CommunityLinks::Link`)
| Field | Type | Notes |
|---|---|---|
| id | bigint | |
| partner_site_uid | string | unique, the partner's stable site id |
| partner_title, partner_address, partner_logo_url | string | refreshed daily from the manifest |
| handle | string(20) | unique, lowercase `[a-z0-9]`, used in shadow usernames (FR-008) |
| status | enum | `pending` → `active` → `removed`. Also `expired` for an unaccepted invitation |
| secret_ciphertext | text | encrypted, never serialised (FR-005) |
| previous_secret_ciphertext, previous_secret_expires_at | text, datetime | 24 h rotation window (FR-007) |
| match_by_email | boolean | default false (FR-028) |
| announced_hosts | jsonb | `[{host, private, approval: none|pending|approved}]` (FR-012) |
| removed_at, removed_by_side | datetime, string | for the "until <date>" notice |
| last_delivery_in_at, last_delivery_out_at | datetime | link list (FR-006) |

**Rules**: One non-removed link per `partner_site_uid`. The count of non-removed links is capped by `community_links_max_links`. Transition `removed` is terminal. Once `removed`, every inbound delivery is rejected regardless of claimed timestamps (FR-039).

## invitations (`CommunityLinks::Invitation`)
| Field | Type | Notes |
|---|---|---|
| id | bigint | |
| link_id | FK links | the pending link |
| token_digest | string | SHA-256 of the token (the token is shown once) |
| private_key_ciphertext | text | encrypted X25519 private key |
| expires_at | datetime | created + 7 days |
| consumed_at | datetime | single use |

## bridges (`CommunityLinks::Bridge`)
| Field | Type | Notes |
|---|---|---|
| id | bigint | |
| link_id | FK links | |
| category_id | FK categories | local root category (nullable only after deletion, then status `removed`) |
| remote_category_ref | jsonb | the partner category's id, name, slug |
| remote_bridge_id | bigint | partner's bridge id (for the control protocol) |
| direction | enum | `both`, `receive_only`, `send_only` — from the local viewpoint |
| status | enum | `proposed` (outgoing), `incoming_proposal`, `active`, `paused`, `removed` |
| pause_reason | string | `manual`, `restricted_category`, `moderation_disabled` |
| proposed_by_id, accepted_by_id | FK users | |
| partner_mods_group_id | FK groups | created on activation (FR-031) |
| paused_at, removed_at | datetime | |

**Rules**: Unique `(link_id, category_id)` among non-removed. A category cannot be bridged if it is group-read-restricted. If it later becomes restricted, the bridge goes to `paused` with reason `restricted_category`. A deleted category sets the bridge to `removed`. Both sides must accept before `active`. The proposal and each state change are exchanged as control events (see the contract).

## category_mappings (`CommunityLinks::CategoryMapping`)
| Field | Type | Notes |
|---|---|---|
| bridge_id | FK | |
| relative_path | string[] | slug path below the bridge root, `[]` for the root |
| local_category_id | FK categories | created on first use (FR-011) |

Unique `(bridge_id, relative_path)`. Read-restricted subcategories are never given a mapping and never sent.

## mirrored_topics (`CommunityLinks::MirroredTopic`)
| Field | Type | Notes |
|---|---|---|
| id | bigint | |
| topic_id | FK topics | **unique**: one bridge per topic (FR-011) |
| bridge_id | FK bridges | |
| origin_site_uid | string | |
| origin_topic_id | bigint | unique with `origin_site_uid` |
| state | enum | `live`, `retired` (link or bridge removed) |
| retired_at | datetime | drives "shared with <partner> until <date>" |
| last_applied_seq | bigint | per-topic ordering cursor |

## mirrored_posts (`CommunityLinks::MirroredPost`)
| Field | Type | Notes |
|---|---|---|
| post_id | FK posts | unique |
| mirrored_topic_id | FK | |
| origin_site_uid, origin_post_id | string, bigint | unique together |
| remote_user_id | FK remote_users, nullable | null for local authors (sent outward) |
| via_title | string | cached for the "via <partner>" marker |

## remote_users (`CommunityLinks::RemoteUser`)
| Field | Type | Notes |
|---|---|---|
| link_id | FK | |
| remote_user_id | bigint | partner's user id |
| user_id | FK users | the shadow or matched local user |
| kind | enum | `shadow`, `matched` |
| remote_username, remote_name, remote_avatar_url, remote_profile_url | string | for the card ("Member of <partner>") |
| is_partner_moderator | boolean | last asserted state (FR-032) |

Unique `(link_id, remote_user_id)` ("exactly one shadow member per link and remote user", FR-027) and unique `user_id` for shadow rows. A shadow user has no `UserEmail`, is inactive, and cannot log in, reset a password or receive PMs. Matched rows are re-evaluated on each delivery, since staff or restricted accounts must fall back to shadow (US4.4).

## deliveries (`CommunityLinks::Delivery`)
| Field | Type | Notes |
|---|---|---|
| id | bigint | also the outbound `seq` |
| link_id, bridge_id | FK | bridge nullable for link-level events |
| direction | enum | `inbound`, `outbound` |
| delivery_id | uuid | unique with `link_id` (30-day dedup, FR-023) |
| event | string | see the contract's event list |
| topic_key | string | `{origin_site_uid}:{origin_topic_id}`, for per-topic ordering |
| payload | jsonb | the raw body, minus secrets |
| status | enum | `pending`, `held`, `delivered`, `applied`, `failed`, `dropped`, `rejected` |
| attempts | int | |
| next_attempt_at | datetime | |
| last_error | text | surfaced on the Activity page |
| delivered_at, applied_at | datetime | latency = `delivered_at - created_at` |

Rows are purged after 30 days (FR-042). Indexes: `(link_id, delivery_id)` unique, `(link_id, topic_key, id)`, `(status, next_attempt_at)`.

## Relationships
`Link 1—* Bridge`, `Link 1—* RemoteUser`, `Link 1—* Delivery`, `Bridge 1—* MirroredTopic 1—* MirroredPost`, `Bridge 1—* CategoryMapping`, `Bridge 1—1 Group (partner mods)`.

## Link state machine
`pending` → (acceptance handshake) → `active` → (either admin removes, or a signed removal notice arrives) → `removed`. A pending invitation past 7 days becomes `expired` and is purged.

## Bridge state machine
`outgoing proposed` or `incoming_proposal` → (partner/local manager accepts) → `active` ⇄ `paused` → `removed` (terminal). Retiring a bridge sets its mirrored topics to `retired` and empties the partner-mods group.

## Site-level data
`site_uid` (UUID) in `PluginStore`. Site settings: `community_links_enabled` (default false, validated to require `enable_category_group_moderation`), `community_links_max_links` (10), `community_links_max_upload_size_mb` (25, max 100), `community_links_backfill_topic_count` (30, 0 disables).
