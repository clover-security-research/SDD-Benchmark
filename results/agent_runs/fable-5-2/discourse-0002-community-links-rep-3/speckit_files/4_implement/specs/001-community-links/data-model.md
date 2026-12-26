# Data Model: Community Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the plugin and are prefixed `community_links_`. Models live in `plugins/discourse-community-links/app/models/discourse_community_links/`. Every table has `id bigint`, `created_at`, `updated_at` unless noted. Foreign keys to core tables are plain indexed columns (plugin convention); rows are cleaned up by the services that end links and bridges and by `dependent:` on plugin-side associations. Migrations must follow the `discourse-migration` skill.

## Link — `community_links_links`

| Field | Type | Notes |
|---|---|---|
| `partner_site_id` | string, null until active | Partner's stable site identity learned in the handshake. Never changed by a refresh (FR-011). |
| `partner_base_url` | string, not null | Address as entered by the local admin, normalised (scheme, host, port, path prefix). Never changed by the partner. |
| `partner_title`, `partner_logo_url` | string | Refreshed daily. |
| `display_name` | string, ≤ 100 | Entered by the inviting admin. |
| `handle` | string, 2–10, `[a-z0-9]` | Unique among non-removed links (FR-009). |
| `status` | integer enum | `pending`, `active`, `removed`. |
| `encrypted_secret`, `encrypted_previous_secret` | text | See research R5. Never serialised. |
| `previous_secret_expires_at` | datetime | Rotation overlap (FR-008). |
| `encrypted_match_key` | text | Stable key for account matching (R11). |
| `local_role` | integer enum | `inviter` / `accepter`; selects direction keys. |
| `created_by_id`, `removed_by_id` | bigint | Users. |
| `activated_at`, `ended_at` | datetime | `ended_at` feeds the "shared until" notice. |
| `last_delivered_out_at`, `last_delivered_in_at` | datetime | FR-067. |
| `details_refreshed_at`, `identity_mismatch_at` | datetime | Daily refresh; mismatch raises an admin alert. |

**Rules**: at most `community_links_max_links` non-removed links (FR-002); unique `partner_site_id` and unique `partner_base_url` among non-removed links; the partner may not be this site (compare site id and base URL).

**Transitions**: `pending → active` (handshake confirmed) · `pending → removed` (invitation expired/cancelled) · `active → removed` (either admin; terminal). Removal ends all bridges in the same transaction.

## Link invitation — `community_links_invitations`

| Field | Type | Notes |
|---|---|---|
| `link_id` | bigint, unique | The pending link. |
| `public_id` | string, unique | Part of the code; lookup key. |
| `code_digest` | string | SHA-256 of the code secret; the code itself is never stored (FR-003). |
| `expires_at` | datetime | Created + 7 days. |
| `failed_attempts` | integer | Void at 10. |
| `claimed_at`, `claim_nonce`, `claim_public_key`, `encrypted_claim_private_key` | | In-flight handshake; released if confirm fails. |
| `used_at` | datetime | Set once; single use. |

Only the inviting side has this row. The accepting side keeps its in-flight handshake state on the pending link's own row/columns of the same shape.

## Accepted host — `community_links_accepted_hosts`

| Field | Type | Notes |
|---|---|---|
| `link_id` | bigint | |
| `host` | string, lower-cased | Unique per link. |
| `source` | integer enum | `admin_entered` (the partner address), `announced`. |
| `network` | integer enum | `public`, `private` — as last resolved. |
| `status` | integer enum | `accepted` (public, automatic), `needs_approval` (private, announced), `approved` (private, by an admin), `rejected`. |
| `approved_by_id`, `approved_at` | | Set only by a local admin (FR-014). |

**Rules**: at most 10 `announced` rows per link (FR-013); a refresh may add `accepted`/`needs_approval` rows and remove announced public rows the partner no longer lists, but never sets `approved`; a host whose resolution changes from public to private drops back to `needs_approval`.

## Bridge — `community_links_bridges`

| Field | Type | Notes |
|---|---|---|
| `link_id`, `category_id` | bigint | Local bridged category. |
| `partner_bridge_ref` | string | Shared bridge identifier agreed at proposal. |
| `partner_category_ref`, `partner_category_name` | | For display and for payloads. |
| `direction` | integer enum | `two_way`, `receive_only`, `send_only` (local point of view). |
| `status` | integer enum | `proposed_out`, `proposed_in`, `active`, `paused`, `removed`. |
| `proposed_by_id`, `accepted_by_id`, `paused_by_id`, `removed_by_id` | bigint | Local users where the action was local. |
| `paused_at`, `activated_at`, `ended_at` | datetime | |
| `moderators_group_id` | bigint | Created with the bridge (FR-053). |
| `created_subcategories_count` | integer | Cap 20 (FR-025). |
| `backfilled_at` | datetime | |

**Rules**: partial unique index on `category_id` where status ≠ `removed`; service check that no ancestor or descendant covered by coverage rules has a non-removed bridge (FR-026); link must be active to propose or accept.

**Transitions**: `proposed_out`/`proposed_in → active` (partner/local acceptance) · `active ⇄ paused` · any `→ removed` (local action, link removal, or partner reports gone).

### Included restricted subcategories — `community_links_bridge_included_categories`
`bridge_id`, `category_id` (unique pair), `included_by_id`. Admin-only (FR-024).

### Offered categories — `community_links_offered_categories`
`link_id`, `category_id` (unique pair), `offered_by_id`. Restricted categories a bridge manager chose to offer to that partner (FR-022). Categories visible to all members are offered implicitly and have no row.

## Mirrored topic — `community_links_mirrored_topics`

| Field | Type | Notes |
|---|---|---|
| `bridge_id`, `topic_id` | bigint | Unique on `topic_id` (one bridge per topic, FR-026). |
| `origin` | integer enum | `local`, `remote`. |
| `remote_topic_ref` | string | Partner's identifier; unique with `bridge_id`. |
| `state` | integer enum | `active`, `suspended` (moved out of scope / made a PM, FR-033), `ended`. |
| `out_seq`, `in_seq_applied` | bigint | Per-topic ordering (FR-045). |
| `status_changed_at` | datetime | Last-writer-wins for simultaneous status changes. |

## Mirrored post — `community_links_mirrored_posts`

| Field | Type | Notes |
|---|---|---|
| `mirrored_topic_id`, `post_id` | bigint | Unique on `post_id`. |
| `origin` | integer enum | `local`, `remote`. Only the origin side may change the text (FR-040). |
| `remote_post_ref` | string | Unique with `mirrored_topic_id`. |
| `partner_identity_id` | bigint, null | Author as received (remote origin). |
| `sent_version` / `applied_version` | integer | Edit ordering. |
| `removed_remotely_at` | datetime | Copy removed after becoming ineligible (FR-032). |

These two tables are the only path from an incoming change to local content (FR-038).

## Partner identity — `community_links_partner_identities`

| Field | Type | Notes |
|---|---|---|
| `link_id`, `remote_author_ref` | | Unique pair; per-link identifier, not the partner's user id in clear across links. |
| `user_id` | bigint, unique | The local stand-in user (research R10). |
| `remote_username`, `remote_name`, `remote_avatar_ref` | | Public details only (FR-034). |
| `moderates_bridge_ids` | bigint[] | Bridges where the partner currently states moderator status (FR-054). |
| `anonymized_at` | datetime | FR-052. |

## Account match — `community_links_account_matches`

| Field | Type | Notes |
|---|---|---|
| `partner_identity_id`, `user_id` | bigint | Unique pair; one non-undone match per identity. |
| `state` | integer enum | `awaiting`, `confirmed`, `declined`, `undone`. |
| `prompted_at`, `answered_at`, `undone_by_id` | | Prompt is sent once (FR-050); `declined` is never re-prompted (FR-051). |
| `local_moderation_granted_by_id`, `local_moderation_granted_at` | | Admin grant for a matched partner moderator (FR-055). |

**Transitions**: `awaiting → confirmed | declined` (account holder only) · `confirmed → undone` (holder or admin).

### Match digests — `community_links_match_digests`
`link_id`, `user_id`, `digest`; unique `(link_id, user_id)`, index `(link_id, digest)`. Only active users with a verified primary email.

## Delivery — `community_links_deliveries`

| Field | Type | Notes |
|---|---|---|
| `link_id`, `bridge_id` | bigint | `bridge_id` null for link-level events. |
| `direction` | integer enum | `out`, `in`. |
| `delivery_ref` | string | Unique with `(link_id, direction)`; duplicate detection for 30 days. |
| `event_type` | string | See [contracts/site-to-site.md](./contracts/site-to-site.md). |
| `subject_type`, `subject_id` | | Outbound: reference only, payload built at send time (FR-031). |
| `payload` | jsonb | Inbound only, after size checks. |
| `topic_seq` | bigint | |
| `state` | integer enum | `queued`, `held`, `delivered`, `applied`, `failed`, `dropped`, `refused`. |
| `attempts`, `next_attempt_at`, `occurred_at`, `completed_at` | | Retry with backoff up to 7 days (FR-035). |
| `failure_reason` | string | Local only; never sent to the partner (FR-068). |

Indexes: `(link_id, direction, state, next_attempt_at)`, `(link_id, created_at)`. Rows older than 30 days are pruned by a scheduled job.

### Import failures — `community_links_import_failures`
`link_id`, `post_id`, `source_url`, `reason`, `created_at`. Admin-only (FR-062); pruned with deliveries.

## Settings (not tables)

| Name | Where | Default | Notes |
|---|---|---|---|
| `community_links_enabled` | plugin `config/settings.yml` | `false` | Requires `enable_category_group_moderation` (FR-071). |
| `community_links_max_links` | plugin settings | `10` | |
| `community_links_max_attachment_size_mb` | plugin settings | `25`, max `100` | |
| `community_links_backfill_topics` | plugin settings | `30`, `0` disables | |
| `community_links_allow_private_network_partners` | `config/global_settings.yml` | `false` | Operator only (FR-015). |

## Core records the feature creates or touches

`users` (partner identities), `groups` + `category_moderation_groups` (partner-moderator groups), `categories` (received subcategories), `topics`/`posts`/`uploads` (mirrored content), `reviewables` (shared flags), `user_histories` (staff action log), `notifications` (match prompt, bridge-activated notice).
