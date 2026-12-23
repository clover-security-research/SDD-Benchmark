# Data Model: Community Links

This model is a local replica of a two-site relationship. UUIDs are exchanged across the protocol; local integer primary keys remain internal. Link and bridge removal are soft state changes so prior shared content and staff audit records remain available.

## Entities

### CommunityLink

One trusted partner relationship as stored on the local site.

- `id`: local primary key
- `public_id`: UUID shared by both sites
- `partner_site_id`: stable partner instance UUID
- `partner_base_url`, `partner_title`: confirmed partner identity
- `status`: `pending`, `active`, or `removed`
- `current_secret`, `current_key_id`: current request signing credential and version
- `previous_secret`, `previous_key_id`, `previous_secret_expires_at`: optional rotation overlap, at most 24 hours
- `removed_at`, `in_flight_until`: link removal time and 72-hour inbound grace deadline
- `last_successful_inbound_at`, `last_successful_outbound_at`: operational health timestamps
- timestamps

Validation: unique `public_id` and partner site identity per local site; HTTPS origin with no credentials, fragment, or unapproved port; link count cannot exceed `community_links_max_links`; removed links cannot be reactivated by delivery traffic. Credential values are write-only to admin actions and excluded from logs and serializers.

### CommunityLinkInvitation

Single-use invitation issued by a local administrator.

- `community_link_id`, `issued_by_id`
- `token_digest`: digest of the random high-entropy invitation code; never store or log the clear code
- `expires_at`: seven days after issue
- `consumed_at`, `accepted_partner_site_id`
- timestamps

Validation: one active token per invitation; acceptance is atomic; expired or consumed tokens cannot establish a different link. Repeated acceptance by the same partner is idempotent within the accepted link state.

### CommunityLinkBridge

Mutually approved mapping between a local category tree and one partner category tree.

- `public_id`: UUID used by both sites
- `community_link_id`
- `local_root_category_id`
- `partner_root_category_id`: partner UUID, not its local integer ID
- `direction`: `both`, `send_only`, or `receive_only`
- `status`: `proposed`, `active`, `paused`, or `removed`
- `proposed_by_id`, `accepted_by_id`, `accepted_at`, `paused_at`, `removed_at`
- `backfill_state`: queued/running/complete/failed and last processed cursor
- timestamps

Validation: active requires acceptance on both replicas; both categories must remain visible and authorized to their approving managers; no topic can map to more than one bridge; descendant categories are resolved dynamically so new descendants are covered. Paused bridges retain eligible deliveries for up to seven days.

### CommunityLinkCategory

Mapping from a bridge's category tree to a partner category UUID.

- `community_link_bridge_id`, `local_category_id`, `partner_category_id`
- `parent_partner_category_id`, `is_root`
- timestamps

Validation: unique local category per bridge and unique partner category per bridge. Populate lazily for descendants when content or category manifests require it; category deletion or moves update/retire mappings through category lifecycle integration.

### CommunityLinkTopic

Stable conversation identity for a local topic mirrored through one bridge.

- `community_link_bridge_id`, `local_topic_id`
- `origin_site_id`, `origin_topic_id`: UUID identity on the originating site
- `partner_topic_id`: UUID identity on the other side
- `last_applied_sequence`: canonical sequence assigned by the topic's originating site
- `is_sequence_coordinator`: true on the topic's originating site
- `sharing_ended_at`
- timestamps

Validation: unique local topic ID across all bridges enforces the one-bridge-per-topic rule; unique origin/partner topic identity within a link prevents duplicate local topics. Keep the mapping after a topic moves outside the bridged tree and after the link is removed.

### CommunityLinkPost

Identity mapping for each post in a mirrored conversation.

- `community_link_topic_id`, `local_post_id`
- `origin_site_id`, `origin_post_id`, `partner_post_id`
- `origin_author_id`: partner UUID
- timestamps

Validation: unique local post and unique origin post per link. Parent post mapping must exist before a reply is applied; missing-parent deliveries remain retryable and cannot attach to another topic.

### CommunityLinkAuthor

Partner identity mapped to a non-login local author record.

- `community_link_id`, `partner_author_id`, `local_user_id`
- `partner_username`, `display_name`, `avatar_url`, `profile_url`
- timestamps

Validation: unique partner author per link; local user is marked as a remote-only Community Links identity, has no usable email/password, cannot authenticate or receive email, cannot be auto-converted from a staged account, and receives no ordinary group membership from the link. Do not persist email match values. A matching active local user is referenced directly instead of creating a second author.

### CommunityLinkDelivery

Durable inbound inbox or outbound outbox event.

- `community_link_id`, optional `community_link_bridge_id`
- `direction`: `inbound` or `outbound`
- `delivery_id`: globally unique origin-generated UUID
- `topic_origin_id`, optional `topic_sequence`
- `event_type`: topic/post submission or canonical create, edit, move, state change, recovery/deletion, flag, or flag resolution
- `status`: `queued`, `processing`, `applied`, `retrying`, `failed`, `rejected`, or `expired`
- `occurred_at`, `first_attempt_at`, `last_attempt_at`, `next_attempt_at`, `completed_at`
- `attempt_count`, `failure_code`, `failure_detail`
- `payload`: JSONB snapshot required for supported event application and retries; clear after terminal retention where possible
- `duplicate_of_id`, optional `response_metadata`
- timestamps

Validation: unique `(community_link_id, direction, delivery_id)`; ordered application by coordinator-assigned topic sequence; partner-originated replies are retryable submissions to the coordinator and only the canonical sequenced event is mirrored; retries stop after seven days; pause, removal, and 72-hour in-flight rules are checked on every apply; record enough failure detail for administrators without exposing secrets or unrelated post content.

### CommunityLinkReviewable

Maps mirrored flag/review state across the two sites.

- `community_link_id`, `community_link_post_id`, `local_reviewable_id`
- `origin_site_id`, `origin_reviewable_id`
- `status`, `resolved_at`, `resolved_by_id`
- timestamps

Validation: unique local and origin reviewable identities per link; resolution delivery is idempotent and updates only the mapped mirrored flag.

### CommunityLinkAuditEvent

Staff-visible audit record for invitation, link acceptance/removal/secret rotation, bridge proposal/acceptance/pause/resume/removal, and security-relevant protocol failures.

- `community_link_id`, optional `community_link_bridge_id`, `actor_id`
- `action`, `details` (allow-listed metadata only), `created_at`

Validation: no invitation token, shared secret, raw email, or full post body in audit details. Retain removed-link audit history.

## Relationships and State

- A `CommunityLink` owns invitations, bridges, deliveries, authors, and audit events.
- A `CommunityLinkBridge` belongs to one link and maps two category roots; it covers their descendants while active.
- A topic can have zero or one `CommunityLinkTopic` mapping. Its posts map through `CommunityLinkPost`.
- A mirrored post's author maps through `CommunityLinkAuthor` or directly to a matched active local user.
- `CommunityLinkDelivery` is the durable source of truth for delivery retries, ordering, duplicates, and operational measurements.
- A removed link or bridge stops new cross-site application but retains topic/post mappings and displays a sharing-ended notice on shared topics.

## Site Settings

Add `enable_community_links` (default false), `community_links_max_links` (default 10), `community_links_max_upload_size_mb` (default 25, maximum 100), and `community_links_backfill_topics` (default 30, minimum 0). Site-level validation prevents enabling the feature unless `enable_category_group_moderation` is true. Dependent settings are hidden or inactive while Community Links is disabled.
