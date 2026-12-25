# Phase 0 Research: Community Links

All items from Technical Context are resolved. There are no open NEEDS CLARIFICATION markers. Each decision was made without a product owner, as the task instructions require.

## R1. Protocol transport: plain controllers, not the JSON:API Kit

- **Decision**: Site-to-site endpoints are plain Rails controllers under `/community-links/v1/*`, JSON bodies, HMAC-signed. The JSON:API Kit is not used and not modified.
- **Rationale**: The protocol is an RPC-style signed message channel, not a resource API with sparse fieldsets, includes, or pagination. `CLAUDE.md` and `CODEOWNERS` make the Kit owner-controlled (`@Flink`, contact `@discourse/dev-xp`), and nothing here requires a change to it. A forced fit would likely need Kit changes.
- **Alternatives**: JSON:API Kit resources (rejected: no fit, and would risk needing owner-approved changes); core `/admin/api` keys (rejected: those are human-admin credentials, not per-link shared secrets).

## R2. Link handshake and secret derivation

- **Decision**: The invite creates a random 32-byte token (shown once) bundled with the inviter's address in the code. Only a digest is stored, with a 7-day expiry and single use. The acceptor calls the inviter's `POST /community-links/v1/handshake` with the token and its own address and a fresh nonce. The inviter responds with its nonce. Both derive `secret = HKDF-SHA256(token, nonce_a || nonce_b, "community-links v1")`. The token is then burned and the secret never leaves the servers, so it is never displayed. It is encrypted at rest with the existing secret-key-base derived key.
- **Rationale**: Meets FR-001 (derived, never displayed). Each admin confirms partner details before activation (FR-005): the acceptor's UI fetches `describe` first and asks for confirmation before calling the handshake. Requests are authenticated by the HMAC of the body.
- **Alternatives**: Exchanging public keys (more complex, no benefit given the trusted-admin assumption); showing the secret to admins (rejected by FR-001).

## R3. Request authentication, replay and de-duplication

- **Decision**: Headers carry link id, timestamp, delivery id and `HMAC-SHA256(secret, method|path|timestamp|delivery_id|sha256(body))`. Verification uses `ActiveSupport::SecurityUtils.secure_compare`. A 5-minute clock skew window is accepted. Delivery ids are unique per link in `community_links_deliveries` for 30 days (FR-004). During rotation the previous secret is also accepted for exactly 24 hours (FR-003), enforced via `previous_secret_expires_at`, and a scheduled job clears it.
- **Rationale**: Constant-time, replay-bounded, and the duplicate check is a DB unique index, so it is race-free.
- **Alternatives**: mTLS (operationally heavy for private-network partners).

## R4. Ordering, idempotency and retries

- **Decision**: Each outgoing delivery gets a per-topic monotonically increasing `sequence`, assigned in the capturing transaction. The receiver stores `last_applied_sequence` per mirrored topic and takes a `DistributedMutex` per mirrored topic while applying. A delivery with a higher-than-next sequence is re-enqueued (the gap means an earlier one is in flight). A lower sequence is a no-op. A reply whose parent post is not mirrored yet is retried up to 10 times, 30 seconds apart (FR-018). Outgoing retries use backoff 1 min → 6 h over 7 days (FR-019). Only an explicit HTTP 410 with the code `bridge_gone` ends retries, and every other failure, including 4xx and 5xx, is retryable.
- **Rationale**: Gives exactly-once, in-order application without distributed transactions. Captured in the same DB transaction as the change via an `after_commit`-safe outbox row, so a crash cannot drop a change.
- **Alternatives**: Redis streams (new infrastructure); timestamps for ordering (clock skew).

## R5. Echo prevention and conversation identity

- **Decision**: Every mirrored topic and post carries `(origin_link_id | local, origin_topic_uuid, origin_post_uuid)`. UUIDs are assigned by the origin site and used in all references, so moves never split a topic (FR-016). Changes applied by the applier run inside `CommunityLinks.applying_remote_change { }` (a thread-local flag) which the event capture checks, so nothing received is queued back (FR-018). A topic belongs to at most one bridge via a unique index on topic id (FR-010).
- **Rationale**: Simple, testable, and independent of topic ids or category moves.
- **Alternatives**: Using local ids (break on moves); comparing content hashes to detect echoes (fragile).

## R6. SSRF and the link-scoped private-host allowance

- **Decision**: `SafeFetcher` wraps `FinalDestination` and enforces the following:
  - Only the partner's address host and hosts in its announced list are fetched. A host that resolves to a private address is allowed only if there is a row in `community_links_approved_hosts` for that link and host, created by an admin (FR-028).
  - Loopback, link-local (169.254.0.0/16 and fe80::/10) and cloud-metadata addresses (169.254.169.254, `fd00:ec2::254`, metadata hostnames) are rejected before any approval is considered.
  - The check runs on every redirect hop (max 3) and on the IP actually connected to, via a custom resolver passed to `FinalDestination::HTTP` and `validate_uri` per hop.
  - The approval is not placed in the global `allowed_internal_hosts` setting, because that is site-wide, not link-scoped. The approval is checked inside the fetcher only.
  - Plain `http` is allowed only for approved private hosts.
- **Rationale**: Mirrors the `CLAUDE.md` SSRF rules. `FinalDestination::HTTP` filters IPs at connect time only, so per-hop URL validation is added.
- **Alternatives**: Adding approvals to `allowed_internal_hosts` (rejected: global scope, not link-scoped); trusting announced hosts (rejected: partner could aim fetches at internal services).

## R7. Identity: stand-in users and matching

- **Decision**:
  - Stand-in user per `(link, remote_user_id)`, username `<partner_username>.<link_handle>` (made unique with a numeric suffix), no email (a non-deliverable placeholder satisfying `UserEmail` validation using the reserved `.invalid` TLD, with notifications and login disabled), no password, `active: true` but excluded from login paths. A user custom field links them to the link for the profile card "Member of <Partner>".
  - Matching: the identifier is `HMAC-SHA256(link_secret_derived_match_key, normalized_verified_primary_email)`. The key is derived per link, so the same address hashes differently on every link and cannot be probed without being a linked partner. Matching is used only when the link's `identity_matching` is on, the partner says its address is verified, the local email is verified, and the user is active, non-staff and has not opted out (a user preference). Raw emails are never sent.
- **Rationale**: Addresses the spec's identity and impersonation assumptions.
- **Alternatives**: An unsalted hash (rejected in the spec's Assumptions); automatic matching (rejected).

## R8. Moderation mirroring and partner-moderators group

- **Decision**: Each bridge creates an automatic, ownerless group with staff-only visibility and attaches it with `CategoryModerationGroup`. `enable_category_group_moderation` must be on, and the settings page prompts for it. Stand-in members are added or removed on the partner's `is_moderator` claim only. Matched local users are never touched. Moderation actions by stand-in users arrive as delivery events and are applied through the normal `PostDestroyer`, `PostRevisor` and `TopicStatusUpdater` with the stand-in user as actor. Flags use a `community_links_flag` event creating a `ReviewableFlaggedPost` without flagger identity; resolving sends a `flag_resolved` event.
- **Rationale**: Stays inside what category group moderation already allows (FR-025).

## R9. Policy bypass on applied posts

- **Decision**: The applier calls `PostCreator` with `skip_validations`-style options only for the limits listed in FR-015 (trust-level limits, rate limiters, slow mode, approval queue, minimum length, new-user link limits). Ban, suspension and silence checks for matched users, watched words and blocked words, maximum post size and cooking safety are still evaluated. The capability is gated by the thread-local applying flag, so it cannot be reached from user input.
- **Rationale**: Keeps the exception narrow and explicit.

## R10. Visibility rules

- **Decision**: A category is bridgeable by category managers only if `category.read_restricted` is false, and the same applies to every subcategory at mirror time. The restricted case needs a `community_links_bridge_approvals` record by an admin. Making a bridged category restricted afterwards sets `paused_by_restriction` through a `category_updated` hook until re-approved. The public site description lists only categories visible to everyone (FR-033).

## R11. Admin and category UI

- **Decision**: Admin pages (links list, invite/accept flows, activity, approvals) follow skill `discourse-admin-ui` and use FormKit and ui-kit. The category "Community links" tab is added through the plugin outlet or API for category settings. The "via <Partner>" badge is a post-metadata decoration rendered from a serialized flag.
- **Alternatives**: A standalone page for category managers (rejected: managers expect it in category settings).

## R12. Observability and retention

- **Decision**: Deliveries record event, direction, status, attempts, last error, `queued_at`, `completed_at` for latency. A scheduled job purges rows older than 30 days. The activity page aggregates per day in SQL (median via `percentile_cont`). Every admin action goes through `StaffActionLogger` custom actions (FR-031).
