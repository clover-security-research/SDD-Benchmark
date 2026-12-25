# Phase 1 Data Model: Community Links

**Feature**: `001-community-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables belong to the plugin (`plugins/discourse-community-links/db/migrate`), are prefixed `community_link`, and are created by ordinary additive migrations (load `.skills/discourse-migration` before writing them). No core table is altered. Models live in `app/models/discourse_community_links/`. Every table has `id bigint`, `created_at`, `updated_at` unless noted.

"uid" columns are identifiers that appear on the wire. Foreign keys to core tables (`users`, `topics`, `posts`, `categories`, `groups`, `reviewables`) are plain indexed `bigint` columns, as is usual for plugins.

## Site identity (not a table)

- `PluginStore` key `site_id` in namespace `discourse-community-links`: random UUID, generated once, never changed. It is the site's identity in manifests and deliveries.

## `community_links` — Link

| Column | Type | Notes |
|---|---|---|
| `partner_site_id` | string, null | Partner's site id; null while we are the inviter and nobody has accepted. |
| `partner_title` | string(255), not null | Display name entered by the admin until the manifest is read; refreshed daily. |
| `partner_base_url` | string(2000), not null | Normalised `https` origin. Immutable once active (FR-005). |
| `partner_logo_url` | string(2000), null | Refreshed daily. |
| `handle` | string(8), not null | Lowercase `[a-z0-9]{2,8}`; suffix for shadow usernames. Immutable once active. |
| `status` | integer enum, not null | `pending: 0, active: 1, removed: 2`. |
| `role` | integer enum, not null | `inviter: 0, acceptor: 1`. |
| `invitation_uid` | string, null | Present on inviter-side pending rows. |
| `invitation_expires_at` | datetime, null | Created + 7 days. |
| `encrypted_handshake_key` | text, null | Cleared when the link becomes active. |
| `encrypted_secret` | text, null | Current link secret, encrypted (research §4). |
| `encrypted_previous_secret` | text, null | |
| `previous_secret_expires_at` | datetime, null | Rotation + 24 h. |
| `last_delivery_in_at` / `last_delivery_out_at` | datetime, null | Last successful delivery per direction (FR-008). |
| `manifest_refreshed_at` | datetime, null | |
| `activated_at`, `removed_at` | datetime, null | |
| `created_by_id`, `removed_by_id` | bigint, null | Users. |

Indexes: unique `partner_site_id` where `status <> 2`; unique `handle` where `status <> 2`; unique `invitation_uid`; `status`.

Validation and rules:

- Count of rows with `status = active`, or `status = pending` and `invitation_expires_at > now`, must be below `community_links_max_links` to invite or accept (FR-001; expired invitations stop counting).
- `partner_base_url` must be `https`, must not be our own base URL; `partner_site_id` must not equal our site id or another non-removed link's (FR-005).
- Secrets are write-only attributes; no serializer includes them.

State transitions:

```text
(invite) → pending ──handshake ok──▶ active ──remove (either side)──▶ removed
              └──expired / cancelled──▶ removed
(accept) ─────────────handshake ok──▶ active
```

`removed` is terminal. Re-linking the same partner creates a new row.

## `community_link_hosts` — hosts a link may be fetched from

| Column | Type | Notes |
|---|---|---|
| `link_id` | bigint, not null | |
| `host` | string(253), not null | Lowercased hostname. |
| `kind` | integer enum, not null | `site: 0, upload: 1`. |
| `private_network_approved` | boolean, not null, default false | Research R4. |
| `approved_by_id`, `approved_at` | bigint / datetime, null | |
| `announced` | boolean, not null, default true | False once the partner stops announcing it; kept for audit, not used for fetches. |

Indexes: unique `(link_id, host)`.

Rules: the `site` row's host is the host of `partner_base_url` and never changes. `upload` rows are replaced by the daily refresh (FR-052); a host that reappears keeps its earlier approval only if it was never un-announced.

## `community_link_bridges` — Bridge

| Column | Type | Notes |
|---|---|---|
| `uid` | string, not null | UUID chosen by the proposing side; same value on both sites. |
| `link_id` | bigint, not null | |
| `category_id` | bigint, null | Local bridged category. Null on the receiving side only if the named category no longer exists. |
| `partner_category_id` | bigint, not null | Category id on the partner site. |
| `partner_category_name` | string, not null | For display. |
| `direction` | integer enum, not null | From **our** side: `two_way: 0, receive_only: 1, send_only: 2`. Stored mirrored on the partner. |
| `status` | integer enum, not null | `proposed: 0, active: 1, paused: 2, removed: 3`. |
| `proposed_by_us` | boolean, not null | |
| `paused_by_us`, `paused_by_partner` | boolean, not null, default false | `status = paused` when either is true. |
| `partner_mods_group_id` | bigint, null | |
| `proposed_by_id`, `accepted_by_id`, `removed_by_id` | bigint, null | Local users. |
| `accepted_at`, `paused_at`, `removed_at` | datetime, null | |
| `backfilled_at` | datetime, null | |

Indexes: unique `(link_id, uid)`; unique `category_id` where `status in (0,1,2)`; `partner_mods_group_id`.

Validation and rules:

- **FR-016**: on propose and on accept, reject if the category, any ancestor or any descendant is the `category_id` of another non-removed bridge.
- Only a bridge manager of `category_id` may propose/accept/decline/pause/resume/remove (FR-011, FR-012).
- `sends?` = status active and direction in (two_way, send_only); `receives?` = status active and direction in (two_way, receive_only).

State transitions:

```text
proposed ──accept (other side's manager)──▶ active ⇄ paused
   │                                          │        │
   └──decline / withdraw──▶ removed ◀──remove / link removed / partner says gone
```

On `→ active`: create partner-mods group + `CategoryModerationGroup` row (FR-040), enqueue backfill (FR-019). On `→ removed`: delete the `CategoryModerationGroup` row, clear group membership (FR-046), set `ended_at` on its shared topics, discard queued outbound deliveries.

## `community_link_shared_topics` — Shared topic record

| Column | Type | Notes |
|---|---|---|
| `topic_id` | bigint, not null | Local topic. |
| `bridge_id` | bigint, not null | |
| `origin_site_id` | string, not null | Our site id or the partner's (FR-031). |
| `origin_topic_id` | bigint, not null | Topic id on the origin site. |
| `out_seq` | integer, not null, default 0 | Last sequence number we assigned to an outbound delivery for this topic. |
| `in_seq` | integer, not null, default 0 | Last inbound sequence number applied. |
| `ended_at` | datetime, null | Set when the bridge/link ends or the topic becomes a personal message (FR-060). |

Indexes: unique `topic_id` (FR-018: one bridge per topic); unique `(bridge_id, origin_site_id, origin_topic_id)`.

Rules: a row with `origin_site_id = ours` is created **only** by the outbound path (first send or backfill). A row with the partner's origin is created only by an inbound `topic.create` on an active receiving bridge. Inbound resolution of any topic reference goes through the second unique index for the delivery's bridge; no row → refuse `not_shared` (FR-026).

## `community_link_shared_posts` — Shared post record

| Column | Type | Notes |
|---|---|---|
| `post_id` | bigint, not null | Local post. |
| `shared_topic_id` | bigint, not null | |
| `origin_site_id` | string, not null | |
| `origin_post_id` | bigint, not null | |
| `synced_digest` | string(64), null | SHA-256 of the last raw/title/tags synced in either direction (echo suppression). |
| `credited_as` | integer enum, null | For mirrored posts: `shadow: 0, matched: 1` (FR-065). Null for local posts. |

Indexes: unique `post_id`; unique `(shared_topic_id, origin_site_id, origin_post_id)`.

## `community_link_remote_authors` — Remote author record

| Column | Type | Notes |
|---|---|---|
| `link_id` | bigint, not null | |
| `partner_user_id` | bigint, not null | User id on the partner site. |
| `partner_username` | string, not null | For the profile link (FR-034). |
| `user_id` | bigint, not null | Local account. |
| `kind` | integer enum, not null | `shadow: 0, matched: 1`. |
| `last_seen_at` | datetime, not null | |

Indexes: unique `(link_id, partner_user_id)`; unique `user_id` where `kind = 0` (a shadow user belongs to exactly one link and one remote author, FR-033, FR-038); `user_id`.

Rules: a `shadow` row's user is created by the applier and guarded against email, password, staff roles, API keys and impersonation. The mapping is fixed once created; a later change in the fingerprint does not re-point it.

## `community_link_email_fingerprints` — Email fingerprint

| Column | Type | Notes |
|---|---|---|
| `user_id` | bigint, not null | |
| `fingerprint` | string(64), not null | Hex SHA-256 of the lowercased primary email. |

Indexes: unique `user_id`; `fingerprint`.

Rules: maintained from `UserEmail` commit callbacks for primary emails and removed on user destroy/anonymise; backfilled in batches by a job when the plugin is first enabled. Never serialised. Matching eligibility is evaluated at match time against `users` (FR-036, research R1).

## `community_link_deliveries` — Delivery

| Column | Type | Notes |
|---|---|---|
| `uid` | string, not null | UUID chosen by the sender. |
| `link_id` | bigint, not null | |
| `bridge_id` | bigint, null | Null for link-level kinds. |
| `direction` | integer enum, not null | `outbound: 0, inbound: 1`. |
| `kind` | string(40), not null | See protocol contract. |
| `shared_topic_id` | bigint, null | Set when known. |
| `origin_topic_ref` | string, null | `<site_id>:<topic_id>` for ordering before the shared topic exists locally. |
| `seq` | integer, null | Per-topic sequence. |
| `payload` | jsonb, not null | Outbound: what we send. Inbound: what we received. The whole row is deleted after 30 days. |
| `status` | integer enum, not null | `queued: 0, held: 1, sent: 2, applied: 3, failed: 4, dropped: 5, refused: 6, discarded: 7`. |
| `attempts` | integer, not null, default 0 | |
| `next_attempt_at` | datetime, null | |
| `last_error` | string(1000), null | |
| `media_errors` | jsonb, null | Per-attachment import failures (FR-049). |
| `queued_at` | datetime, not null | Sender's queue time. |
| `received_at`, `completed_at` | datetime, null | `completed_at` = acknowledged (outbound) or applied (inbound). |

Indexes: unique `(link_id, direction, uid)` (FR-055); `(direction, status, next_attempt_at)`; `(link_id, direction, created_at)`; `(shared_topic_id, direction, seq)`; `created_at` for pruning.

Status transitions:

```text
outbound: queued ⇄ held ──▶ sent | failed (7 days) | dropped (held > 7 days) | discarded (bridge/link ended)
inbound:  queued ──▶ applied | failed (prerequisite never arrived / apply error) | refused (policy)
```

Requests that fail authentication are not stored. Requests that authenticate but are refused by state (paused, wrong direction, not shared, moderator claim missing) are stored as `refused` with the reason (US4 scenario 6, edge cases).

## `community_link_shared_flags` — flag pairing

| Column | Type | Notes |
|---|---|---|
| `reviewable_id` | bigint, not null | Local `ReviewableFlaggedPost`. |
| `shared_post_id` | bigint, not null | |
| `uid` | string, not null | Flag id shared by both sites. |
| `origin_site_id` | string, not null | |
| `resolved_at` | datetime, null | |

Indexes: unique `(shared_post_id, uid)`; `reviewable_id`.

## Core records the plugin creates or changes

| Core model | How it is used |
|---|---|
| `User` | Shadow users (no `UserEmail`, no password, TL0). Identified through `community_link_remote_authors`. |
| `Group`, `GroupUser` | One partner-mods group per bridge; membership driven by deliveries. |
| `CategoryModerationGroup` | Row added while the bridge is active, removed when it ends. |
| `Category`, `CategoryGroup` | Subcategories auto-created under the bridged category with copied permissions. |
| `Topic`, `Post`, `PostRevision`, `Upload` | Mirrored content via `PostCreator`, `PostRevisor`, `PostDestroyer`, `UploadCreator`. |
| `ReviewableFlaggedPost` | Mirrored flags. |
| `UserHistory` | Staff action log entries via `StaffActionLogger#log_custom`. |

## Site settings (`config/settings.yml`)

| Setting | Type / default | Notes |
|---|---|---|
| `community_links_enabled` | bool, `false`, client | Validator requires `enable_category_group_moderation` (FR-062). |
| `community_links_max_links` | integer, `10`, min 1 | FR-001. |
| `community_links_max_attachment_size_mb` | integer, `25`, min 1, max 100 | FR-047. |
| `community_links_backfill_topics` | integer, `30`, min 0 | FR-019; 0 disables. |
| `community_links_match_staff_accounts` | bool, `false`, hidden | Research R1. |
| `community_links_max_delivery_bytes` | integer, `1048576`, hidden | FR-057. |
| `community_links_max_deliveries_per_minute` | integer, `1800`, hidden | FR-057. |

## Requirement coverage by entity

| Entity | Requirements |
|---|---|
| Link, hosts | FR-001 to FR-010, FR-050 to FR-052, FR-058, FR-059 |
| Bridge | FR-011 to FR-019, FR-040, FR-046, FR-054 |
| Shared topic / post | FR-018, FR-020 to FR-032, FR-060 |
| Remote author, fingerprint | FR-033 to FR-039, FR-042 |
| Delivery | FR-029, FR-030, FR-049, FR-053 to FR-057, FR-064 |
| Shared flag | FR-045 |
