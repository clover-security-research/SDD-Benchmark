# Data Model: Community Links

**Feature**: 001-community-links | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables are plugin-owned, prefixed `community_links_`, created by plugin migrations (`.skills/discourse-migration`). No changes to core tables. Foreign keys use `id` integers as in core. Timestamps are `created_at`/`updated_at` unless noted.

## Entities

### Link (`community_links_links`)

One pairing with one partner community.

| Field | Type | Notes |
|---|---|---|
| `partner_title` | string, not null | Shown on badges and notices (FR-003) |
| `partner_base_url` | string, not null | Normalised `https://` base address; plain HTTP only if the host is in `upload_hosts` (FR-033) |
| `partner_logo_url` | string, null | From the partner manifest |
| `partner_site_id` | string, not null | Partner's stable site identifier from the manifest; unique per local site |
| `handle` | string(8), not null, unique | Short handle in remote usernames (`maya.nwc`) |
| `secret_current` | text, not null | Encrypted at rest (`ActiveSupport::MessageEncryptor` with a key derived from `Rails.application.secret_key_base`) |
| `secret_previous` | text, null | Encrypted; cleared 24 h after rotation (FR-005) |
| `secret_previous_expires_at` | datetime, null | |
| `fingerprint_key` | text, not null | Encrypted; derived at creation; stable across rotation (research D8) |
| `status` | string, not null | `pending`, `active`, `removed` |
| `removed_at` | datetime, null | Starts the 72 h inbound window (FR-040) and the notice date (FR-038) |
| `last_delivered_in_at` / `last_delivered_out_at` | datetime, null | Shown on the link list (FR-004) |
| `manifest_refreshed_at` | datetime, null | Daily refresh (FR-037) |

Indexes: unique (`handle`); unique (`partner_site_id`); index (`status`).

Validation: count of non-removed links ≤ `community_links_max_links` (FR-001), enforced in the invite service.

### Upload host (`community_links_upload_hosts`)

Hosts the partner announced for uploads, refreshed daily (FR-037).

| Field | Type | Notes |
|---|---|---|
| `link_id` | FK, not null | |
| `host` | string, not null | Hostname; checked against each URL before fetch |
| `scheme_allowed_http` | boolean, default false | Set from the manifest; HTTP only where true (FR-033) |

Unique (`link_id`, `host`).

### Invitation (`community_links_invitations`)

| Field | Type | Notes |
|---|---|---|
| `link_id` | FK, null | Set when accepted |
| `code_digest` | string, not null, unique | Digest of the one-time code; code shown once (FR-002) |
| `created_by_id` | FK users | Admin |
| `expires_at` | datetime, not null | created_at + 7 days |
| `used_at` | datetime, null | Single use |
| `status` | string | `open`, `used`, `expired`, `revoked` |

### Bridge (`community_links_bridges`)

A category here paired with a category on the partner.

| Field | Type | Notes |
|---|---|---|
| `link_id` | FK, not null | |
| `category_id` | FK categories, not null | Local bridged category (its subtree is covered, FR-010) |
| `partner_category_ref` | string, not null | Partner's stable category identifier |
| `partner_category_name` | string | For display |
| `direction` | string, not null | `two_way` (default), `receive_only`, `send_only` (FR-008) |
| `status` | string, not null | `proposed`, `active`, `paused`, `removed` (FR-009, FR-011) |
| `proposed_by_id` | FK users | |
| `moderation_group_id` | FK groups, null | Staff-only group, no owners (FR-028) |
| `backfill_count` | integer, default 30 | Copied on activation; 0 disables (FR-013) |
| `paused_at` / `removed_at` | datetime, null | |

Indexes: unique (`link_id`, `category_id`) where status ≠ `removed`; index (`status`).

Constraint: a category subtree is bridged at most once per link (sub-rule of FR-012).

### Mirrored topic (`community_links_mirrored_topics`)

| Field | Type | Notes |
|---|---|---|
| `topic_id` | FK topics, unique, not null | The local copy |
| `bridge_id` | FK, not null | Carries it (FR-012: at most one bridge) |
| `origin` | string, not null | `local` or `remote`: which site created it |
| `origin_topic_ref` | string, not null | Topic identifier in the origin site's terms (always origin ids, per PRD §7) |
| `next_sequence` | bigint, default 0 | Per-topic sequence counter, row-locked when enqueueing (research D4) |
| `removed_notice_at` | datetime, null | Set when the link is removed (FR-038) |

Unique (`origin`, `origin_topic_ref`, `bridge_id`). Index (`bridge_id`).

Topic moves out of the bridged tree keep the row; the topic is not mirrored while outside the tree, and replies keep following it (FR-018, US2 edge case).

### Mirrored post (`community_links_mirrored_posts`)

| Field | Type | Notes |
|---|---|---|
| `post_id` | FK posts, unique, not null | |
| `origin` | string, not null | `local` or `remote` |
| `origin_post_ref` | string, not null | Post identifier in origin terms |
| `mirrored_topic_id` | FK, not null | |

Unique (`origin`, `origin_post_ref`, `mirrored_topic_id`).

### Remote identity (`community_links_remote_identities`)

One per (link, partner user). Backed by a `users` row with `staged: true` and no `user_emails` row (research D8).

| Field | Type | Notes |
|---|---|---|
| `link_id` | FK, not null | |
| `partner_user_ref` | string, not null | Partner's stable user identifier |
| `user_id` | FK users, unique, not null | The backing user |
| `partner_display_name` / `partner_avatar_url` | string | Updated from items |
| `partner_profile_url` | string | Target of the "Member of" link (FR-024) |

Unique (`link_id`, `partner_user_ref`).

### Email fingerprint (`community_links_email_fingerprints`)

Used only for matching (FR-025/026). Never contains an email.

| Field | Type | Notes |
|---|---|---|
| `user_id` | FK users, unique, not null | Primary email owner |
| `fingerprint` | string, not null, indexed | `HMAC-SHA256(fingerprint_key, lower(primary_email))` per link key, stored as one row per (user, link) |
| `link_id` | FK, not null | Fingerprint key is link-scoped |

Unique (`link_id`, `user_id`). Index (`link_id`, `fingerprint`). Recomputed on primary-email change (FR-026).

Note on keys: because the key is per link, a fingerprint table row exists per (link, user) and is refreshed when the user's primary email changes. Rows are deleted when a link is removed.

### Delivery (`community_links_deliveries`)

Outbound items and received items. Doubles as the dedupe log for inbound (FR-021).

| Field | Type | Notes |
|---|---|---|
| `link_id` | FK, not null | |
| `bridge_id` | FK, null | Null for link-level items (removal, rotation) |
| `direction` | string, not null | `outbound`, `inbound` |
| `delivery_id` | uuid, not null | Sender-generated (research D5) |
| `item_type` | string, not null | `topic_create`, `post_create`, `post_edit`, `topic_status`, `topic_move`, `post_delete`, `post_recover`, `reviewable_resolved`, `flag`, `moderator_status`, `link_removed`, `secret_rotated`, `bridge_proposed`, `bridge_accepted`, `bridge_removed`, `upload`, `category_created` |
| `mirrored_topic_id` | FK, null | Ordering scope (FR-020) |
| `sequence` | bigint, null | Per-topic order (outbound) |
| `status` | string, not null | `queued`, `sent`, `received`, `applied`, `parked`, `failed`, `duplicate`, `paused`, `held`, `gone` |
| `attempts` | integer, default 0 | |
| `next_attempt_at` | datetime, null | Drives the poller (D3) |
| `last_error` | text, null | Shown on activity page (FR-035/045) |
| `payload` | jsonb, not null | Raw content payload (outbound) or received body (inbound); never partner-rendered HTML for display |
| `first_attempt_at` / `completed_at` | datetime | Median latency (FR-045) |

Indexes: unique (`link_id`, `direction`, `delivery_id`); index (`status`, `next_attempt_at`); index (`mirrored_topic_id`, `sequence`); index (`created_at`) for the 30-day purge.

### Lifecycle summaries

- **Link**: `pending` (invitation created or accepted, awaiting the other side's confirmation) → `active` (both confirmed) → `removed` (either side removed; terminal). Rotation keeps `active` and sets `secret_previous`.
- **Bridge**: `proposed` → `active` (partner accepted; backfill queued) ↔ `paused` (held items up to 7 days; resumed in order) → `removed` (terminal; mirrored topics become read-only copies, FR-011).
- **Delivery (outbound)**: `queued` → `sent` → (partner `applied`); or `queued` → retries → `failed` after 7 days; `gone` from partner → bridge `removed` on sender side (FR-022). Items on a `paused` bridge stay `paused`/`held` (FR-011).
- **Delivery (inbound)**: `received` → `applied`; or `received` → `parked` (≤ 10 attempts, 30 s apart) → `failed`; repeated id → `duplicate` (acknowledged, ignored).
- **Mirrored topic**: `removed_notice_at` set when its link is removed; content stays; new items rejected for it in both directions (FR-038), except inbound items queued before `removed_at` within 72 h (FR-040).

## Validation rules (from the spec)

| Rule | Where enforced | Spec |
|---|---|---|
| Links ≤ max (default 10) | `Link` invite service | FR-001 |
| Invitation single use, 7-day expiry, shown once | `Invitation` model + accept service | FR-002, US1 |
| Only admins create/accept/remove/rotate links | Guardian + controller | FR-006 |
| Bridge activates only after partner acceptance | `Bridge` state transition | FR-009 |
| One bridge per topic | Unique index on `community_links_mirrored_topics.topic_id` | FR-012 |
| Whisper/hidden/small-action/PM never sent | Outbound payload builder | FR-015 |
| Remote identity cannot log in, has no email | Staged user, no `user_emails` row; request spec | FR-023 |
| Secret rotation: previous accepted 24 h | Signing verifier | FR-005 |
| Inbound dedupe 30 days | Unique index + purge job | FR-021 |
| Inbound window 72 h after removal, inbound only | Inbound verifier checks `removed_at` and `sent_at` on item | FR-040 |
| Upload size ≤ configured MB (max 100) | Media service | FR-032 |

## Entities not persisted

- Partner moderator status: carried on each item as a boolean and applied to the bridge's moderation group membership (FR-029). No separate table.
- Partner user profile data (display name, avatar, profile URL): kept on `community_links_remote_identities` only.
