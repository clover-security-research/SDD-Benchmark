# Data Model: Community Links

**Feature**: `001-community-links` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the bundled plugin `plugins/discourse-community-links` and are created by plugin migrations in `plugins/discourse-community-links/db/migrate/`, following the `discourse-migration` skill. Models are namespaced under `DiscourseCommunityLinks::` with `self.table_name` set explicitly. Timestamps (`created_at`, `updated_at`) are on every table unless noted. Enum-like columns are integers backed by Ruby `enum` hashes.

## Entity overview

```text
CommunityLink 1───* CommunityLinkInvitation (A side only; pending link created on invite)
CommunityLink 1───* CommunityLinkApprovedHost
CommunityLink 1───* CommunityLinkBridge ───1 Category (local root)
                                        ───1 Group   (partner moderators)
CommunityLinkBridge 1───* CommunityLinkTopic ───1 Topic   (unique topic_id → at most one bridge)
CommunityLinkBridge 1───* CommunityLinkPost  ───1 Post
CommunityLink 1───* CommunityLinkRemoteAuthor ───0..1 User (shadow), 0..1 User (confirmed local)
CommunityLink 1───* CommunityLinkDelivery
CommunityLink 1───* CommunityLinkEmailKey ───1 User
CommunityLinkBridge 1───* CommunityLinkReviewable ───1 Reviewable
```

---

## CommunityLink — `community_links`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| partner_site_id | string(36), null | Partner's manifest `site_id`. Null while the link is pending. Unique where not null and status ≠ removed |
| partner_title | string(255) | From manifest; refreshed daily |
| partner_display_name | string(100), not null | Name the admin typed on invite or accept |
| partner_base_url | string(255), not null | `https://host`; no path, port 443, no userinfo, no IP literal |
| partner_logo_url | string(1000), null | |
| handle | string(20), not null, unique among non-removed | Short handle used in shadow usernames, e.g. `nwc`. Derived from the display name, lowercased `[a-z0-9]`, editable by the admin before accept |
| upload_hosts | jsonb, default `[]` | Public hosts accepted from the manifest |
| pending_internal_hosts | jsonb, default `[]` | Announced hosts that resolve to internal addresses; awaiting approval |
| secret_ciphertext | text, null | MessageEncryptor AES-256-GCM. Null when pending or removed |
| previous_secret_ciphertext | text, null | Kept while `rotated_at > now - 24h` |
| rotated_at | datetime, null | |
| status | integer, not null | `pending: 0, active: 1, removed: 2` |
| removed_at | datetime, null | |
| created_by_id | integer FK users, not null | |
| last_manifest_refresh_at | datetime, null | |
| last_success_out_at / last_success_in_at | datetime, null | Denormalised for the list view (FR-043) |

**Validations**: `partner_base_url` must pass `PartnerUrl.valid?` (https, host only, `FinalDestination.new(url).validate_uri`). The count of non-removed links must be ≤ `community_links_max_links` (default 10) when creating (FR-002). `handle` must match `/\A[a-z0-9]{2,20}\z/`.

**State transitions**:

```text
(invite on A)  → pending ──(handshake completes)──→ active ──(remove)──→ removed
(accept on B)  ─────────────────────────────────────→ active
pending ──(invite expires / admin deletes)──→ removed
```

- `removed` is terminal. On entering it, the system clears `secret_ciphertext` and `previous_secret_ciphertext`, removes all bridges, marks every queued outbound delivery `cancelled`, and sends a signed removal notice before wiping the secret (FR-007).
- Methods: `secret`, `previous_secret_if_valid` (nil after 24 h), `verify_signature(...)`, `derived_key(info)` (HKDF from the secret, used for email keys).

## CommunityLinkInvitation — `community_link_invitations`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| community_link_id | bigint FK, not null | The pending link created at invite time |
| nonce_digest | string(64), not null, unique | SHA-256 hex of the nonce; the nonce itself is never stored |
| expires_at | datetime, not null | `created_at + 7 days` |
| used_at | datetime, null | Set atomically by `UPDATE ... WHERE used_at IS NULL AND expires_at > now()` |
| created_by_id | integer FK users | |

**Rules**: single use, 7-day validity, compared with a constant-time digest comparison (FR-001, US1 AS4).

## CommunityLinkApprovedHost — `community_link_approved_hosts`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| community_link_id | bigint FK, not null | |
| host | string(255), not null | Lowercased hostname; unique per link |
| approved_by_id | integer FK users, not null | |

Approval and revocation are logged as staff actions (`community_link_host_approved` / `_revoked`). Only these hosts are passed to `SSRFDetector.with_additional_allowed_hosts` for this link's calls (FR-031).

## CommunityLinkBridge — `community_link_bridges`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| uuid | string(36), not null | Shared bridge id across both sites; unique per link |
| community_link_id | bigint FK, not null | |
| category_id | integer FK categories, not null | Local root of the bridged tree |
| partner_category_id | integer, not null | |
| partner_category_name | string(255), not null | |
| direction | integer, not null | Local perspective: `two_way: 0, receive_only: 1, send_only: 2` |
| status | integer, not null | `proposed: 0, active: 1, paused: 2, removed: 3` |
| proposed_locally | boolean, not null | True if the proposal came from this site; only the other side can accept |
| proposed_by_id | integer FK users, null | Null when the partner proposed |
| accepted_at / paused_at / removed_at | datetime, null | |
| partner_moderators_group_id | integer FK groups, not null | Created with the bridge (FR-038) |
| opted_in_category_ids | integer[], default `{}` | Restricted subcategories explicitly included (FR-013) |
| auto_created_category_ids | integer[], default `{}` | Max 20 (FR-014) |
| backfill_completed_at | datetime, null | |

**Indexes**: unique `(community_link_id, uuid)`, and a unique partial index on `(category_id)` where `status IN (0,1,2)`, so one live bridge exists per local root category. A nested category inside another bridge's tree is refused by validation, so trees never overlap.

**Validations**: the category must not be uncategorized. There can be no live bridge on the category, any ancestor, or any descendant root.

**State transitions**:

```text
proposed ──(accept by other side)──→ active ⇄ paused
proposed|active|paused ──(remove by either side / link removed / partner says gone)──→ removed
```

Every transition is logged with `log_custom("community_link_bridge_<transition>")` (FR-018). Removing a bridge deletes its partner moderators group's `CategoryModerationGroup` row and the group itself.

## CommunityLinkTopic — `community_link_topics`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| bridge_id | bigint FK, not null | |
| topic_id | integer FK topics, not null, **unique** | One bridge per topic (FR-016) |
| origin | integer, not null | `local: 0, remote: 1` |
| origin_topic_id | integer, not null | The topic id on the site where it was created |
| partner_topic_id | integer, null | The partner's id for this topic (same as `origin_topic_id` when origin is remote) |
| last_applied_sequence | integer, default 0 | Inbound ordering (FR-027) |
| next_outbound_sequence | integer, default 1 | |
| out_of_tree_at | datetime, null | Set when the topic moved outside the bridged tree (FR-028) |
| shared_until | datetime, null | Set on link or bridge removal; drives the "shared until" notice (US5) |

**Indexes**: unique `(bridge_id, origin, origin_topic_id)`.

**Rule (FR-021)**: a row with `origin: local` is created **only** when the topic is first sent to the partner. Inbound references resolve exclusively via `(bridge_id, origin_topic_id)` lookups on this table. A PM topic never gets a row, which a validation enforces.

## CommunityLinkPost — `community_link_posts`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| bridge_id | bigint FK, not null | |
| post_id | integer FK posts, not null, unique | |
| origin | integer, not null | `local`/`remote` |
| origin_post_id | integer, not null | |
| partner_post_id | integer, null | |
| remote_author_id | bigint FK community_link_remote_authors, null | Set for remote-origin posts, used for reassignment on confirm |

**Indexes**: unique `(bridge_id, origin, origin_post_id)`. The presence of this row drives the "via <partner>" badge for remote-origin posts (FR-037).

## CommunityLinkRemoteAuthor — `community_link_remote_authors`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| community_link_id | bigint FK, not null | |
| remote_user_id | integer, not null | |
| remote_username | string(60), not null | |
| remote_name | string(255), null | |
| remote_profile_url | string(1000), null | |
| email_key | string(64), null | HMAC per link (FR-035); present only when the partner reports a verified email |
| shadow_user_id | integer FK users, null | Created lazily, once (FR-033) |
| local_user_id | integer FK users, null | Set only by a local user's confirmation (FR-034) |
| connection_state | integer, not null, default 0 | `none: 0, prompted: 1, confirmed: 2, declined: 3, disconnected: 4` |
| partner_says_moderator | boolean, default false | Suggestion only (FR-039) |
| last_seen_at | datetime | |

**Indexes**: unique `(community_link_id, remote_user_id)`, and unique `(community_link_id, local_user_id)` where `connection_state = 2`.

**Attribution rule**: `attributed_user = confirmed? ? local_user : shadow_user`.

**State transitions**:

```text
none ──(email_key matches eligible local user; one prompt)──→ prompted
prompted ──(user confirms)──→ confirmed ──(user/admin disconnects)──→ disconnected
prompted ──(user declines)──→ declined   (never prompted again on this link)
none|disconnected ──(staff manual connect request)──→ prompted
```

A user is eligible for an automatic prompt only if they are active, not staged, not staff, and have a confirmed primary email.

## CommunityLinkEmailKey — `community_link_email_keys`

| Column | Type | Notes |
|---|---|---|
| community_link_id | bigint FK, not null | |
| user_id | integer FK users, not null | |
| email_key | string(64), not null | `HMAC(link.derived_key("email-match"), lower(primary_email))` |

**Indexes**: unique `(community_link_id, email_key)` and `(community_link_id, user_id)`. Only eligible users are included. Rows are rebuilt on secret rotation and on `user_updated` / email change. Rows are deleted with the link.

## CommunityLinkDelivery — `community_link_deliveries`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| community_link_id | bigint FK, not null | |
| bridge_id | bigint FK, null | Null for link-level events |
| direction | integer, not null | `out: 0, in: 1` |
| delivery_uuid | string(36), not null | Sender-assigned |
| event | string(40), not null | See [contracts/partner-protocol.md](./contracts/partner-protocol.md) event list |
| topic_key | string(60), null | `"<origin site_id>:<origin_topic_id>"`, used for ordering and the job mutex |
| sequence | integer, null | Per-topic sequence from the sender |
| payload | jsonb, not null | Pruned to `{}` after apply or failure to save space; metadata kept |
| status | integer, not null | `queued: 0, sending: 1, sent: 2, received: 3, applied: 4, failed: 5, cancelled: 6, duplicate: 7` |
| attempts | integer, default 0 | |
| next_attempt_at | datetime, null | Backoff from 1 min to 6 h; 10 × 30 s for parent-missing |
| last_error | string(1000), null | |
| warnings | jsonb, default `[]` | For example upload failures (FR-032) |
| queued_at | datetime, not null | Sender's queue time; used for latency only, never for authorization |
| applied_at / sent_at | datetime, null | |

**Indexes**: unique `(community_link_id, direction, delivery_uuid)` for deduplication (FR-027), `(community_link_id, direction, status, next_attempt_at)`, `(community_link_id, topic_key, sequence)`, and `(created_at)` for pruning.

**Retention**: 30 days, enforced by `Jobs::CommunityLinks::PruneDeliveries`.

**Expiry**: outbound rows with `queued_at < now - 7 days` and not yet sent become `failed` with `last_error: "expired"`. This covers the pause-expiry case in US2 AS9.

## CommunityLinkReviewable — `community_link_reviewables`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| bridge_id | bigint FK, not null | |
| reviewable_id | integer FK reviewables, not null, unique | |
| partner_reviewable_id | integer, null | |
| origin | integer, not null | `local`/`remote` |

Links flag review items across sites so that a resolution can be mirrored (FR-041).

## Changes to existing core entities

| Entity | Change | Mechanism |
|---|---|---|
| `Group` | One staff-visible group per bridge (`community_link_mods_<bridge_id>`) | Created by `Bridges::Accept` / `Bridges::Propose` service |
| `CategoryModerationGroup` | Row linking the bridge group to the bridged category | Same service |
| `User` (shadow identity) | `staged: true, active: false`, `.invalid` email, email level never; `unstage!` guarded | `Identity::FindOrCreateShadow` service; plugin `User` prepend |
| `Category` | Auto-created subcategories (≤20 per bridge) inheriting the root's `category_groups` | `Inbound::ResolveCategoryPath` |
| `Upload` | Created for mirrored media, owned by the attributed user | `UploadCreator#create_for` |
| `Notification` | A `custom` type notification for "Is this you on <partner>?" | `Identity::PromptLocalUser` |
| `UserHistory` | `custom_staff` entries with `custom_type` `community_link_*` | `StaffActionLogger#log_custom` |
| Site settings | See plan.md, "Site settings" | `plugins/discourse-community-links/config/settings.yml` |

## Validation rules traced to requirements

| Rule | Where | Requirement |
|---|---|---|
| ≤ max non-removed links | `CommunityLink` validation, `Links::Invite` policy | FR-002 |
| HTTPS, port 443, no IP literal | `PartnerUrl` validator + `FinalDestination#validate_uri` | FR-005 |
| Code single use, 7-day expiry | `CommunityLinkInvitation` atomic update | FR-001 |
| Previous secret valid ≤ 24 h | `CommunityLink#previous_secret_if_valid` | FR-006 |
| Inbound refs only via bridge mapping rows | `Inbound::*` reference policy | FR-021 |
| One bridge per topic | unique `community_link_topics.topic_id` | FR-016 |
| ≤ 20 auto-created subcategories | `auto_created_category_ids` length check | FR-014 |
| Partner moderator group members must be confirmed | `Bridges::UpdatePartnerModerators` policy | FR-039 |
| Watched words, max length, max mentions | `Inbound::ContentPolicy` | FR-024 |
| Upload size ≤ setting (≤ 100 MB) | settings `max: 100` + download `max_file_size` | FR-029 |
