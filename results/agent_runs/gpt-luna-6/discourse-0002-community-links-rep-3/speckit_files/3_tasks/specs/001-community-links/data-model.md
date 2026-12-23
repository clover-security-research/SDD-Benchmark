# Data Model: Community Links

This is the proposed relational model for V1. Rails models follow Discourse naming conventions; migrations add foreign keys where ownership is local and unique indexes for all remote identities and delivery deduplication keys.

## CommunityLink

Represents one accepted relationship with a partner Discourse instance.

- `id`: local primary key.
- `federation_id`: stable UUID shared by both peers for this relationship.
- `remote_site_id`: stable peer identifier from its manifest.
- `base_url`: canonical HTTPS origin used for protocol calls.
- `title`, `logo_url`, `link_handle`: cached peer identity and local attribution metadata.
- `status`: `pending`, `active`, `removing`, or `removed`.
- `current_secret_ciphertext`: encrypted HMAC credential.
- `previous_secret_ciphertext`, `previous_secret_expires_at`: temporary credential overlap after rotation.
- `removed_at`, `accept_deliveries_until`: closeout boundary for already queued events (maximum 72 hours).
- `last_successful_inbound_at`, `last_successful_outbound_at`: health summary timestamps.
- `created_by_id`, `accepted_by_id`, `removed_by_id`: staff users responsible for transitions.
- `created_at`, `updated_at`.

Constraints and validation:

- Unique `remote_site_id`; normalize and validate `base_url` as HTTPS and canonical host before persisting.
- Unique `federation_id`.
- Enforce the site's configured maximum links in the link-creation service under a transaction/lock, counting pending and active relationships so concurrent invitations cannot exceed capacity.
- Only `active` links can create new bridges or newly originated deliveries. After removal, accept only deliveries whose persisted `queued_at` predates removal and whose receipt is within `accept_deliveries_until`.
- Credentials are never serialized to admin responses or logs. The previous credential is accepted only until its expiry.

## CommunityLinkInvitation

Represents the inviting site's single-use bootstrap capability.

- `id`, `community_link_id` (nullable until acceptance), `created_by_id`.
- `token_digest`: digest of a cryptographically random token; plaintext is shown once to the inviting administrator and not stored.
- `partner_base_url`, `proposed_title`: inviter's expected partner identity/address.
- `status`: `pending`, `redeemed`, `accepted`, `expired`, or `revoked`.
- `expires_at`: exactly seven days from creation.
- `redeemed_at`, `accepted_at`, `consumed_by_site_id`: atomic single-use state.
- `created_at`, `updated_at`.

Validation: compare token digests in constant time; allow redemption only before expiry and while pending. Repeated acceptance requests with the same handshake ID return the existing outcome and do not create another link.

## CategoryBridge

Represents a bilateral agreement between category managers.

- `id`, `community_link_id`.
- `federation_id`: stable UUID shared by both peers for this bridge.
- `local_category_id`: local root category.
- `remote_category_id`: peer root category ID.
- `direction`: `two_way`, `receive_only`, or `send_only`, from this site's perspective.
- `status`: `proposed`, `active`, `paused`, or `removed`.
- `backfill_count`: resolved count captured at acceptance (zero disables backfill).
- `proposed_by_id`, `accepted_by_id`, `paused_by_id`, `removed_by_id`.
- `proposed_at`, `accepted_at`, `paused_at`, `removed_at`, `created_at`, `updated_at`.
- `moderation_group_id`: local group associated to categories in this bridge.

Constraints and validation:

- A proposal/accept/pause/resume/remove action requires `Guardian#can_edit_category?` on the relevant local root. The peer independently checks its manager's authority before acceptance.
- Bridge only activates for an active link and after partner acceptance. Respect the feature's dependency on category group moderation.
- Unique `federation_id`.
- Active topic membership must be unique across bridges on a site. Enforce that invariant in the bridge assignment service and a database-backed shared-topic mapping constraint.
- Direction is evaluated independently at each peer; map the selected direction to the peer's inverse direction during agreement.

## CommunityLinkCategory

Maps remote category tree nodes to local categories for a bridge.

- `id`, `category_bridge_id`, `remote_category_id`, `local_category_id`.
- `remote_parent_category_id`, `created_at`, `updated_at`.

Constraints and validation:

- Unique `(category_bridge_id, remote_category_id)` and unique `(category_bridge_id, local_category_id)`.
- Resolve tree membership dynamically from local category ancestry, so future descendants are included. Create/update mappings when the peer announces new descendants; do not rely only on the set present at bridge acceptance.
- Verify local category parentage corresponds to the mapped remote parent and enforce local nesting limits.

## CommunityLinkAuthor

Maps one peer account to a local user identity.

- `id`, `community_link_id`, `remote_author_id`, `user_id`.
- `remote_username`, `display_name`, `avatar_url`, `profile_url`.
- `email_match_value`: optional per-link keyed HMAC, never an email or unsalted email digest.
- `is_remote_moderator`, `last_seen_at`, `created_at`, `updated_at`.

Constraints and validation:

- Unique `(community_link_id, remote_author_id)` and one mapping per local `user_id` per link.
- When no active matching local account exists, `user_id` references a non-login staged user created for this mapping. Use an opaque internal address and no usable credential; feature-owned identities must be excluded from conversion/mail flows and retained while referenced by mirrored content.
- On a valid keyed match to an active local user's normalized primary email, map to that user without transmitting or storing the email value in the link protocol.
- Partner moderator status drives membership in the bridge's moderation group; never grant additional rights beyond the local category's native moderation rules.

## SharedTopic and SharedPost

Stable mappings between a conversation's two local representations.

`SharedTopic` fields:

- `id`, `community_link_id`, `category_bridge_id`.
- `local_topic_id`, `remote_topic_id`.
- `origin_site_id`, `origin_topic_id`.
- `last_applied_sequence`, `created_at`, `updated_at`.

`SharedPost` fields:

- `id`, `shared_topic_id`, `community_link_author_id`.
- `local_post_id`, `remote_post_id`.
- `origin_site_id`, `origin_post_id`, `origin_revision`.
- `created_at`, `updated_at`.

Constraints and validation:

- Unique remote and local topic identity per link; unique origin topic identity per site; unique remote and local post identity per shared topic; unique origin post plus revision.
- Keep mappings when a topic moves outside the bridged category tree so later replies continue in the existing shared conversation. Movement controls category placement and future topic-level updates, not identity.
- Reject or defer child posts when their parent mapping/sequence is absent. Never create a reply as a new topic.
- Excluded post types and events have no mapping or delivery record.

## CommunityLinkDelivery

Durable outbox/inbox row for delivery, retry, ordering, and operational health.

- `id`, `community_link_id`, `category_bridge_id` (nullable for control events), `shared_topic_id` (nullable for control events).
- `delivery_id`: globally unique stable event identifier.
- `direction`: `inbound` or `outbound`.
- `origin_site_id`, `origin_event_id`, `conversation_sequence`, `event_type`.
- `queued_at`, `received_at`, `attempted_at`, `completed_at`.
- `status`: `queued`, `pending_parent`, `delivering`, `delivered`, `failed`, `rejected`, or `expired`.
- `attempt_count`, `http_status`, `duration_ms`, `error_code`, `error_detail` (bounded and sanitized).
- `payload_digest`; encrypted/transient payload snapshot while retry is required.

Constraints and validation:

- Unique `(community_link_id, direction, origin_site_id, origin_event_id)` and unique delivery ID.
- Apply only a valid signed event within the bridge direction and link lifecycle. Use timestamp/nonce replay rejection and database uniqueness; keep nonce replay cache short-lived in Redis.
- Preserve sequence per shared conversation. Pending parent events remain retryable and visible as pending; never apply later sequence numbers ahead of a missing required parent.
- Outbound payload is cleared after successful delivery or once the seven-day retry window expires; retain sanitized status, error, timing, and daily aggregates for admin reporting according to the configured event retention policy.
- Track original queue time so unlink closeout cannot accept an event queued after removal.

## CommunityLinkUpload

Tracks media copied from a peer into a local upload.

- `id`, `community_link_id`, `shared_post_id`, `remote_upload_id` (nullable), `remote_url`, `local_upload_id` (nullable).
- `status`: `queued`, `imported`, `failed`, or `rejected`.
- `byte_size`, `content_type`, `source_host`, `error_code`, `error_detail` (bounded/sanitized), `created_at`, `updated_at`.

Constraints and validation:

- Unique `(community_link_id, remote_upload_id)` where an ID is available; also deduplicate by normalized approved URL and content digest within a link.
- Fetch only from the link base host or current manifest upload-host declarations; revalidate every redirect. Enforce the configured limit while streaming before upload creation.
- Create the local copy through `UploadCreator`, rewrite post raw content to local references, and preserve post text/report failure when the import cannot complete.

## Audit and settings

- Use existing staff action logging (`StaffActionLogger`/`UserHistory`) for invite, accept, remove, pause, resume, and secret rotation. Store actor and target references and avoid recording credentials or invitation tokens.
- Add a disabled-by-default master setting, maximum links (default 10), maximum upload size (default 25 MB; maximum 100 MB), and backfill count (default 30, minimum 0). Enforce all limits on the server regardless of UI controls.
