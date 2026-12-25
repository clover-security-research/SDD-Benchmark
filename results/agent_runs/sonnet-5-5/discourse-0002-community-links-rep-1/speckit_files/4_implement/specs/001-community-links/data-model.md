# Data Model: Community Links

All tables are created by plugin migrations (see the migration skill), prefixed `community_links_`. Foreign keys to core tables use `bigint`; timestamps are `datetime`.

## Link (`community_links_links`)
| Field | Notes |
|-------|-------|
| id | PK; sent to the partner as the partner-side reference |
| partner_link_id | id of the same link on the partner (set at handshake) |
| partner_site_id, partner_base_url, partner_title, partner_logo_url | from manifest; refreshed daily |
| handle | short slug used in placeholder usernames; unique, validated `[a-z0-9-]` |
| status | `pending` / `active` / `removed` |
| role | `inviter` / `acceptor` |
| secret_ciphertext, previous_secret_ciphertext, previous_secret_expires_at | encrypted, never serialised; previous valid 24 h |
| fingerprint_salt_ciphertext | per-link salt for email fingerprints |
| invitation_token_digest, invitation_expires_at | SHA-256 digest; single use; 7 days; cleared on use |
| trust_partner_moderators | bool, default false (FR-022) |
| upload_hosts | jsonb array announced by the manifest |
| manifest_fetched_at, last_inbound_at, last_outbound_at | for the link list |
| removed_at, removed_by_id | removal date used in notices |
| created_by_id | admin |

Validations: unique `partner_site_id` among non-removed links (no double links, FR edge case); partner site id ≠ own site id (no self-link); count of non-removed links ≤ `community_links_max_links`.
State: `pending → active → removed`; `pending → removed` (invitation cancelled/expired). `removed` is terminal.

## Approved host (`community_links_approved_hosts`)
`link_id`, `host` (exact name, lowercase), `allow_http` (bool), `approved_by_id`, `created_at`. Unique `(link_id, host)`. Only admin-created; never from the manifest. Creation/removal logged.

## Bridge (`community_links_bridges`)
| Field | Notes |
|-------|-------|
| id, link_id | |
| partner_bridge_id | partner's id for the same bridge |
| local_category_id, partner_category_id, partner_category_name | local category unique across non-removed bridges |
| direction | `two_way` / `receive_only` / `send_only` (as seen locally) |
| status | `proposed_local` / `proposed_remote` / `active` / `paused` / `removed` |
| partner_mods_group_id | per-bridge group |
| proposed_by_id, accepted_by_id, accepted_at | |
| requires_admin_approval | true when local category is not visible to everyone; admin approval recorded in `admin_approved_by_id` |
| paused_by_side | local/remote, so a pause by either side holds traffic |
| backfill_state | `pending` / `running` / `done` |

State transitions: `proposed_* → active` (acceptance by the other side) → `paused ⇄ active` → `removed`; `proposed_* → removed` (declined/cancelled). Link removal sets all bridges `removed`.

## Mirrored topic (`community_links_mirrored_topics`)
`bridge_id`, `topic_id` (local, unique), `origin_link_side` (`local`/`remote`), `remote_topic_id`, `sequence` (outbound counter), `state` (`mirroring` / `paused_visibility` / `frozen` after unlink). Unique `(bridge_id, remote_topic_id)`. A topic appears in at most one row (FR-010).

## Mirrored post (`community_links_mirrored_posts`)
`mirrored_topic_id`, `post_id` (unique), `remote_post_id`, `origin_side`, `remote_updated_at`. Unique `(mirrored_topic_id, remote_post_id)`.

## Remote user (`community_links_remote_users`)
`link_id`, `remote_user_id`, `user_id` (local placeholder or matched), `kind` (`placeholder` / `matched`), `remote_username`, `remote_display_name`, `remote_is_moderator`, timestamps. Unique `(link_id, remote_user_id)`. Placeholder users carry user custom field `community_links_placeholder=true`; they have no email address a person can verify, cannot log in, and can post only via the apply path.

## Email fingerprint (`community_links_email_fingerprints`)
`user_id` (unique), `digest` (per-link keyed hash computed at send time from `user_email_hash`; stored value is the unsalted normalised-email SHA-256 used only as input for the keyed hash), `verified_at`. Maintained on email change/confirmation; rows removed when the email is unverified. Index on `digest` for lookup.

## Delivery (`community_links_deliveries`)
`id`, `delivery_uuid` (sender-generated; unique with `link_id` + direction), `link_id`, `bridge_id`, `topic_key` (for ordering), `direction` (`in`/`out`), `event`, `payload` (jsonb, size-capped; purged with row), `status` (`queued`/`sent`/`applied`/`failed`/`duplicate`/`held`/`expired`), `attempts`, `next_attempt_at`, `error`, `sequence`, `queued_at`, `sent_at`, `applied_at`. Retention: 30 days (scheduled purge); outbound rows held up to 7 days, then `expired`. Indexes: `(link_id, direction, created_at)`, `(topic_key, sequence)`, unique duplicate guard.

## Flag link (`community_links_flag_links`)
`mirrored_post_id`, `reviewable_id`, `remote_flag_id`, `resolved_at`. The reviewable type is `ReviewableCommunityLinksFlag`; payload contains no flagger identity.

## Partner-moderators group
Core `groups` row named `<category-slug>-partner-mods` (unique-suffixed), `visibility_level: staff`, no owners, referenced by `partner_mods_group_id` and attached through `category_moderation_groups`.

## Core data touched (no schema change)
Topic/user custom fields: `community_links_shared_until` (topic), `community_links_placeholder` / `community_links_partner_title` / `community_links_profile_url` (user). Staff action log via `StaffActionLogger#log_custom`.
