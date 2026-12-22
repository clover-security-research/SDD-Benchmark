# Research: Community Links

**Feature**: `001-community-links` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

The Technical Context had no unresolved `NEEDS CLARIFICATION` items after a survey of the repository. Each design question that the spec leaves open is decided below. Nobody was available to answer questions, so every choice here is an informed default and is recorded as such. The spec's own "Security decisions (deviations from the PRD)" are treated as settled requirements. This document only decides *how* to build them.

---

## R-01 Packaging, naming and enablement

- **Decision**: New bundled plugin `plugins/discourse-community-links`, Ruby namespace `DiscourseCommunityLinks`, tables prefixed `discourse_community_links_`, settings prefixed `community_links_` (names fixed by FR-044). `enabled_site_setting :community_links_enabled`. When disabled, every federation route returns 404 (the route constraint checks the setting), no hooks enqueue anything, and jobs exit early.
- **Rationale**: Matches the bundled-plugin conventions in `plugins/discourse-solved` and `plugins/discourse-rss-polling`. The table prefix avoids collisions with core and other plugins.
- **Enabling guard**: A setting validator on `community_links_enabled` refuses `true` while `enable_category_group_moderation` is off. The returned error is translated and tells the admin to turn it on (FR-044, edge case "Category group moderation off"). Bridge proposals also re-check the setting at runtime, in case it is turned off later.
- **Alternatives considered**: Building into core was rejected because the PRD requires a plugin that is off by default. A theme component was rejected because it needs server-side work.

## R-02 Link handshake and secret establishment (FR-001 to FR-004, FR-006, security decision 6)

- **Decision**: An ephemeral **X25519 ECDH** exchange authorised by a single-use link code. The link secret is derived with **HKDF-SHA256** on both sides and never travels on the wire.
  1. **Invite (site A)**:
     - Admin A enters the partner base URL and a display name.
     - A creates a `pending` link and a 32-byte random `code_token`, and stores only `SHA-256(code_token)` (FR-002; the token has high entropy, so an unsalted digest cannot be reversed).
     - The **link code** shown once is `clk1.` + base64url(JSON `{v:1, base_url:A, link_uuid, token}`). It expires 7 days after creation.
  2. **Preview (site B)**:
     - Admin B pastes the code.
     - B fetches A's manifest at `GET {A}/community-links/manifest.json` through `SafeFetcher` (HTTPS only).
     - B checks `protocol_version` compatibility and that `manifest.base_url == code.base_url`.
     - B shows the title, logo (proxied through the local image proxy, never hot-linked) and base URL. Nothing is persisted yet.
  3. **Accept (site B)**:
     - On confirmation, B generates an X25519 keypair and a handle (R-08).
     - B POSTs `{link_uuid, token, b_manifest_url, b_public_key, nonce_b}` to `{A}/community-links/handshake`.
  4. **Handshake (site A)**:
     - A verifies the token (constant-time digest compare, not expired, not used).
     - A requires B's base URL host to equal the host the admin invited. This stops a leaked code being redeemed by a third site.
     - A fetches B's manifest and checks that its `base_url` matches.
     - A generates its own keypair, derives `secret = HKDF(ikm: X25519(a,B), salt: SHA256(code_token), info: "discourse-community-links v1|link_uuid|A_site_id|B_site_id")`, and marks the token used. The link becomes `awaiting_confirmation`.
     - A replies with `{a_public_key, a_site_id, nonce_a}`.
  5. **Key confirmation**:
     - B derives the same secret, stores the link as `active` and sends a signed `link_confirmed` delivery to A's inbox.
     - A marks the link `active` only when that signature verifies. This proves that B holds the secret and controls B's base URL.
     - If confirmation does not arrive within 10 minutes, A reverts the link to `removed`. Spec scenario 3 ("no link is created on either side") holds for failed handshakes, because B persists nothing until step 5 succeeds. If confirmation fails, B removes its row as well.
- **Rotation (FR-006)**:
  - The admin on either side triggers a signed `rotate_secret` exchange: a new ephemeral X25519 exchange inside an inbox delivery signed with the current secret.
  - Both sides keep `previous_secret` and `rotated_at`. Verification accepts the previous secret only while `now − rotated_at < 24 h`.
- **Rationale**: Satisfies "fresh secret, not derivable from the code, never shown, never sent". Ruby 4.0's OpenSSL supports `OpenSSL::PKey.generate_key("X25519")`, `#derive` and `OpenSSL::KDF.hkdf`, so no new dependency is needed. The salt binds the derivation to the authorised code, and the info string binds it to the transcript.
- **Alternatives considered**:
  - Sending a random secret in the handshake response: it would be secret only because of TLS, but it would be "sent", against the spirit of FR-003 and harder to audit.
  - RSA keypairs per site: heavier, and they add long-lived key management.
  - OAuth-style flow: overkill for two admins.

## R-03 Secrets at rest (FR-003)

- **Decision**: Store `secret_ciphertext` and `previous_secret_ciphertext` through a `SecretBox` wrapper around `ActiveSupport::MessageEncryptor` (AES-256-GCM). The key comes from `Rails.application.key_generator.generate_key("discourse-community-links secret/#{RailsMultisite::ConnectionManagement.current_db}", 32)`. Serializers never expose secrets, and model `#inspect` and `#as_json` filter them.
- **Rationale**: Follows the precedents already in the repo: `WebHook#destination_fingerprint` uses `key_generator` per database, and `DiscourseWorkflows::FormTriggerToken` uses `MessageEncryptor`. The repo does not use Rails `encrypts`, so introducing its key configuration would be new operational surface.
- **Consequence (documented in the README)**: Rotating `secret_key_base` makes existing link secrets unreadable. The fix is to rotate each link's secret, or relink.
- **Alternatives considered**: Rails `encrypts` was rejected (it needs a new credentials setup on every hosting environment). Plaintext was rejected (it violates FR-003).

## R-04 Request signing, replay and size limits (FR-024, FR-025, FR-042)

- **Decision**:
  - **Headers**: `Discourse-Community-Links-Link` (link uuid), `Discourse-Community-Links-Signature: sha256=<hex HMAC-SHA256(secret, raw_body)>`, `Content-Type: application/json`. This mirrors the `X-Discourse-Event-Signature` format in `app/jobs/regular/emit_web_hook_event.rb`.
  - **Body fields**: `delivery_id` (UUIDv4) and `sent_at`.
  - **Verification**: `ActiveSupport::SecurityUtils.secure_compare` against the current secret, then against the previous secret if it is inside the 24 h window.
  - **Replay protection**:
    - `delivery_id` is unique per link in `deliveries` (kept for 30 days). A duplicate returns `200 {"status":"duplicate"}` with no effect.
    - `sent_at` must fall within `[now − 8 days, now + 5 min]`. Eight days exceeds the 7-day outbound retry window and is shorter than the 30-day dedup window, so an old signed body can never be replayed after its dedup row is purged.
    - `sent_at` and `queued_at` are **never** used to accept anything after unlink (security decision 5). Only the local link status matters.
  - **Size**: The request is rejected with 413 when `Content-Length` exceeds 1 MiB, or when the body read is cut off at 1 MiB. The limit fits a maximum-length post (`max_post_length`, up to 32 k chars ×4 bytes) plus metadata.
  - **Rate limit**: `RateLimiter.new(nil, "community-links-inbox-#{link.id}", 1200, 60)` plus a burst limiter of 100 per 5 s. When exceeded, the response is 429 with `Retry-After`, and the sender's backoff handles it.
- **Rationale**: Reuses the familiar webhook signature format (spec "Scope and dependencies") and closes the replay gap described in the edge cases.
- **Alternatives considered**: HTTP Message Signatures (RFC 9421) were rejected as more complex with no added value between two copies of the same plugin. mTLS was rejected as infeasible on hosted sites.

## R-05 Outbound pipeline (FR-013 to FR-015, FR-022, FR-023, FR-010)

- **Decision**: A **transactional outbox**.
  - **Event hooks** in `event_hooks.rb`: `:post_created`, `:post_edited`, `:post_destroyed`, `:post_recovered`, `:topic_status_updated` (closed, pinned, visible, archived), `:topic_category_changed` (moves in, out and within the tree), `:topic_destroyed`/`:topic_recovered`, `:flag_created`, `:reviewable_transitioned_to`, and tag changes through `:post_edited` with `topic_changed`.
  - Each hook calls `Outbound::Enqueue`. That service resolves the bridge through `BridgeScope` and checks the send direction and bridge status. It inserts an `outbound` `Delivery` row with a per-topic `sequence` from `topic_sequences` (`UPDATE … SET next_out = next_out + 1 RETURNING`) and enqueues `Jobs::DiscourseCommunityLinks::DeliverOutbound` after commit.
- **Ordering**: `DeliverOutbound` takes a `DistributedMutex` on `cl-out-#{bridge_id}-#{topic_id}` and sends that topic's pending rows in `sequence` order. It stops at the first failure, so later rows wait.
- **Retry**: Backoff is `min(6 h, 1 min × 2^(attempts−1))` with jitter. Rows older than 7 days become `failed_permanently` (FR-023), and the activity page shows them. `ScheduledRetryOutbound` runs every minute and picks rows whose `next_attempt_at` has passed.
- **Responses**:
  - 2xx: `delivered`.
  - 410 `gone`: the bridge (or the link, if `scope: link`) is marked `removed` locally (FR-023, story 7 scenario 5).
  - 4xx other than 408 and 429: `rejected`. These are not retried, because they would only fail again. The error is recorded.
  - 5xx, 408, 429 or network error: retried.
- **Visibility filter (FR-014, security decision 9)**: The payload is built by `OutboundSerializer` from the database, never from the triggering user's view. It applies hard rules:
  - The post is `post_type == regular` (not a whisper, small action or moderator action), not `hidden`, and not deleted (except in delete events).
  - The topic has `archetype == regular` (no PMs) and is inside the bridge tree (`BridgeScope`).
  - The category is readable by the bridged category's read groups. `BridgeScope` excludes subcategories with stricter permissions unless they are included.
  - The raw text is sent with `upload://` short URLs rewritten to absolute URLs (`RawRewriter.outbound`). Cooked HTML is never sent.
- **Moves (FR-015)**: In `topic_category_changed`, a move from inside the tree to outside it sends one `topic_moved_out` event and sets `mirrored_topics.in_tree = false`. Content events for the topic are not enqueued while `in_tree = false`. A move back sends `topic_moved_in` (with the current state of the first post and topic) and sets `in_tree = true`. Content changed while the topic was outside the tree is not sent; the `topic_moved_in` event carries only the current title and status (decision: no catch-up of replies made outside the tree, per FR-015 "only for content created or changed while it was there").
- **Pause (FR-010)**: While paused, outbound rows are created with `status = held`. On resume, held rows become pending in order. `ExpirePausedOutbox` (hourly) marks held rows older than 7 days as `dropped`, and the activity page shows them.
- **Alternatives considered**: One Sidekiq job per event (no ordering, cannot be cancelled). Reusing core `WebHook` (no per-topic ordering, no bridge scoping, no hold or cancel, and it would mix partner trust with admin-configured webhooks).

## R-06 Inbound pipeline (FR-016, FR-017, FR-019 to FR-022, FR-025)

- **Decision**:
  - `Federation::InboxController#create`:
    - CSRF is skipped, there is no session, and `requires_login` is off.
    - It applies the size cap, finds the link by uuid, applies the rate limit and verifies the HMAC.
    - It then calls `Inbound::Receive`. That service parses the event against the contract, checks the link is active and the bridge is active and allows the direction (FR-025), deduplicates, and inserts an `inbound` delivery row.
    - It returns `202`, or `410 {"scope":"link"|"bridge"}` when the link or bridge is removed locally.
  - `Jobs::DiscourseCommunityLinks::ApplyInbound` runs `Inbound::ApplyDelivery` under `DistributedMutex "cl-in-#{bridge_id}-#{origin_topic_key}"`, where `origin_topic_key` is the origin site id plus the origin topic id.
- **Ordering**: Each event carries the sender's per-topic `sequence`. The receiver keeps `topic_sequences.next_in`.
  - If `sequence > next_in`, or the parent topic or post is missing, the job is rescheduled in 30 s, up to 10 attempts, and then the row becomes `failed` (FR-022).
  - If `sequence < next_in`, the event is treated as a duplicate and is a no-op.
- **Scope enforcement (FR-016, FR-017, security decision 3)**:
  - Every reference resolves through `(bridge_id, origin_site_id, origin_id)` lookups in `mirrored_topics` and `mirrored_posts`. **Raw local ids sent by the partner are never trusted.**
  - A reference to *our* content is expressed as `{site_id: <our id>, id: <our id>}`. It is accepted only if a `mirrored_topics` row exists for that local topic with the **same** bridge and `in_tree = true`.
  - Content edits, deletes and recoveries require `mirrored_posts.origin = partner`.
  - Moderation events on local-origin content go through `Inbound::ApplyModeration` (R-10).
  - A reply naming an unknown topic is rejected. It never creates tracking.
- **Rendering (FR-021)**:
  - Only `raw` is used. Any `cooked` key in the payload is rejected by contract validation.
  - Posts are created with `PostCreator` (`skip_validations: true`, `skip_guardian: true`, `bypass_rate_limiter: true`, `import_mode: false` so notifications, search and digests work as normal (FR-018), and `cook_method: regular`). Oneboxes regenerate through the normal `ProcessPost` job.
  - Edits go through `PostRevisor` as the resolved author, with `bypass_rate_limiter`, `skip_validations`, `bypass_bump: false`.
- **Retained checks (FR-019, security decision 10)**: These run **before** `PostCreator` and `PostRevisor`, because `skip_validations` would otherwise skip them:
  - `raw.length <= SiteSetting.max_post_length`, and the title length is within limits.
  - `WordWatcher.new(raw_and_title).should_block?` is false.
  - The mention count is ≤ `max_mentions_per_post`. Over the limit, the post is still created, but mention notifications are suppressed for that post through a request-scoped flag, as core does today.
  - Upload type and size checks happen at import (R-07).
  - A failure rejects the delivery with a recorded error.
- **Group mentions (edge case "Mention flooding")**: The existing `:expand_group_mention_users` modifier in `app/services/post_alerter.rb` returns an empty list for mirrored posts, unless the author resolved to a linked local user who `can_mention?(group)`.
- **Remote posting only through the bridge (FR-020)**: Shadow users get no category permissions. Posting happens only through `skip_guardian` in the apply service. A `Guardian` prepend also denies `can_create_post?`/`can_create_topic?` to shadow users everywhere, as defence in depth.
- **Category paths (edge case)**: `topic_created` carries `category_path` (an array of partner slugs and names below the partner's bridged category). Missing levels are created under the mirrored category, copying its permissions, within `max_category_nesting`. A cap of 50 auto-created categories per bridge applies, counted in `bridges.auto_created_category_count`. When the limit is reached, the topic falls back to the mirrored category.
- **Alternatives considered**: Applying deliveries synchronously in the controller would break SC-007 and lets a slow partner hold Puma threads.

## R-07 Media import and SSRF (FR-036 to FR-041, security decisions 4 and 11)

- **Decision**: `DiscourseCommunityLinks::SafeFetcher` is the single choke point for all link-related fetches (manifest, categories, uploads, handshake POST):
  - **Allowed host set** (per link): the partner base host plus `upload_hosts` from the last manifest. Other URLs are not fetched and stay as external links (FR-037, story 6 scenario 2).
  - **Redirects**: Followed manually, at most 3. Each hop's host must be in the allowed set, and each hop goes through the same IP checks.
  - **Default IP policy**: `FinalDestination.new(url).validate_uri` on each hop, then a connection with `FinalDestination::HTTP`. Its `connect` runs `SSRFDetector.lookup_and_filter_ips`, which honours `blocked_ip_blocks`, the private ranges and TLS verification.
  - **Approved private hosts** (`private_host_approvals` with status `approved`): The plugin resolves the host itself, removes **always-forbidden** ranges (loopback `127.0.0.0/8`, `::1`; link-local `169.254.0.0/16`, `fe80::/10`; `0.0.0.0/8`, `::`; cloud metadata `100.100.100.200`, `fd00:ec2::254`) and anything in `SiteSetting.blocked_ip_blocks`, then sets `http.ipaddr = vetted_ip` on `FinalDestination::HTTP` (Net::HTTP API) so the connection is pinned and cannot be rebound by DNS. TLS verification stays on, and SNI and Host use the hostname.
  - **Scheme**: HTTPS is required. `http` is allowed only for approved hosts (FR-039).
  - **Size**: The body is streamed with a hard cap of `community_links_upload_max_size_mb` and also `SiteSetting.max_attachment_size_kb` / `max_image_size_kb` (the smaller wins). The type is checked with `FileHelper`/`UploadCreator` against `authorized_extensions`.
- **Import flow**:
  - Posts are created first with the remote URLs intact, so SC-001 latency does not depend on media.
  - `Jobs::DiscourseCommunityLinks::ImportUploads` then downloads each referenced URL from the allowed hosts and creates an `Upload` through `UploadCreator` as the resolved author. The upload is deduplicated by SHA-1 (core behaviour), and `for_site_setting: false` is set. `UploadSecurity` applies the receiving category's secure-upload rules (FR-036).
  - The job rewrites the raw text to the `upload://` short URL with `PostRevisor` (`skip_revision: true`, `bypass_bump: true`, as `Discourse.system_user`).
  - Failures leave the URL in place and append the error to `deliveries.last_error` (FR-038).
- **Manifest refresh (FR-041)**: `RefreshManifests` runs daily. New upload hosts are stored. A new host is marked `pending_private` if any of its resolved IPs is private. A pending host is used only through the default policy (public IPs) until an admin approves it. Admins see a notice on the admin page and a dashboard problem check.
- **Rationale**: CLAUDE.md requires `FinalDestination::HTTP` and per-hop `validate_uri`. Per-link approval cannot use the global `allowed_internal_hosts` (site-wide, and it does not block metadata addresses). IP pinning keeps core untouched.
- **Alternatives considered**:
  - A core `SSRFDetector` per-call allowlist: cleaner API, but changes a shared security primitive for one plugin. It could be upstreamed later.
  - `FileHelper.download`: it has no per-hop host allowlist and no IP pinning hook.

## R-08 Identity: shadow users, handles, account links (FR-026 to FR-031, security decisions 1 and 2)

- **Link handle**: Lowercase `[a-z0-9]{2,10}`, unique per site. It defaults to a slug of the partner title, and the admin can edit it at accept or invite time. It is stored on `links.handle`.
- **Shadow users**:
  - Created by `Inbound::ResolveAuthor` with `User.create!` and these attributes: `staged: true`, `active: false`, `approved: true`, `trust_level: 0`, no password, `skip_email_validation: true`, and the email `"#{SecureRandom.hex(16)}@shadow.community-links.invalid"`.
  - **Decision on "no email"**: The `User` model requires a primary email, and core already uses unroutable `.invalid` addresses for bot users (`app/services/user/create_bot.rb`). The RFC 2606 `.invalid` TLD can never deliver. The address is random, never sent to the partner, and never shown to non-staff.
  - `user_option` is set to `email_level: never`, `email_messages_level: never`, `email_digests: false`, `mailing_list_mode: false`.
  - A `User` prepend makes `unstage!` raise for shadow users. `EmailToken`/login flows already exclude staged users (`SessionController` filters `staged: false`). The registration path that unstages by email cannot match a random `.invalid` address, and a guard rejects signup emails ending in `@shadow.community-links.invalid`.
  - `remote_users` maps `(link_id, remote_user_id)` uniquely to `user_id`.
  - **Username**: `UserNameSuggester.suggest("#{remote_username}.#{handle}")`, which handles collisions with numeric suffixes. Display name and avatar update on each delivery. The avatar is fetched through `SafeFetcher` and is rate-limited to one change per day per remote user.
- **Account links (two-sided, FR-030)**:
  1. A local user (logged in on A) chooses "Link my <Partner B> account". A creates an `account_links` row (`pending`, with a random `challenge` stored hashed and a 30-minute TTL) and redirects the user to `{B}/community-links/account-links/confirm?link=<uuid>&challenge=<c>&local_username=<u>`.
  2. On B the user logs in and sees "Confirm that <u> on <A> is you". On confirmation, B sends a signed `account_link_confirm` delivery to A with `{remote_user_id, challenge}` and stores its own `account_links` row as `confirmed`, mirroring the pair.
  3. A matches the challenge (constant-time, single use, not expired) and marks the row `confirmed`. The link is now confirmed by the person on both sites.
  - Either side can revoke at any time, which sends `account_link_revoked`.
  - `ResolveAuthor` attributes a post to a local account **only** through a `confirmed` account link (FR-029). Staff accounts follow the same rule, so they are only reachable through their own confirmation (story 4 scenario 4).
- **Email hash (FR-031)**: This is a suggestion only. It is sent only for users who opted in per link (`user_custom_field` `community_links_suggest_<link_id>`). The value is `HMAC-SHA256(link_secret, normalized_email)` rather than a bare SHA-256, so it cannot be compared across links or against public rainbow tables. On receipt it only produces a "Link your account?" suggestion banner for the matching local user. It never attributes anything.
- **Alternatives considered**:
  - Unsalted email-hash matching (PRD): rejected by the spec.
  - OAuth between sites: much heavier, and the challenge round-trip already proves that the same person is logged in on both sides.

## R-09 Background jobs, queues and throughput (SC-001, SC-007)

- **Decision**:
  - `DeliverOutbound` runs on `default`. Its jobs are small HTTP calls, and SC-001 needs latency.
  - `ApplyInbound` runs on `default`, with a per-link concurrency guard: at most 4 concurrent jobs per link through a Redis semaphore. Excess jobs re-enqueue themselves in 1 s, so a flooding partner cannot starve the queue.
  - `ImportUploads`, `BackfillBridge` and `RefreshManifests` run on `low`.
  - Scheduled jobs: `RetryOutbound` (every 1 min), `ExpirePausedOutbox` (hourly), `CleanupDeliveries` (daily; `delete_all` in batches of 10k for rows older than 30 days), `RefreshManifests` (daily).
- **Rationale**: The inbox does only O(1) work before returning 202, and applying is bounded per link. That meets "20/s without delaying other background work".
- **Alternatives considered**: A dedicated Sidekiq queue was rejected, because hosted operators would need to configure it.

## R-10 Moderation, partner-mods group and review sync (FR-032 to FR-035)

- **Partner-mods group**: `Bridges::Accept` creates `"#{category.slug}-partner-mods"` (truncated to fit the 20-character group name limit, with collision suffixes) with these settings: `visibility_level: staff`, `members_visibility_level: staff`, `mentionable_level: nobody`, `messageable_level: nobody`, `automatic: false`, no owners. It is added to the bridged category's moderation groups through `CategoryModerationGroup` (FR-032). It is removed when the bridge is removed.
- **Membership (FR-033)**: In `ResolveAuthor`:
  - If the author block has `moderator: true` and the author resolves to a **shadow user**, the shadow user is added to the group. With `moderator: false`, it is removed.
  - If the author resolves to a **linked local account**, a `partner_mod_requests` row (`pending`) is created, or `false` cancels it, removes the member, and logs the change.
  - A bridge manager approves or declines the request in the bridge UI. Group membership is never changed for any other group.
- **Inbound moderation (FR-034)**: `Inbound::ApplyModeration` accepts `topic_status`, `post_deleted`, `post_recovered` and `topic_moved` (within the tree only) if:
  1. the target is in scope (R-06);
  2. the acting author resolves to a member of this bridge's partner-mods group; and
  3. `actor.guardian.is_category_group_moderator?(target_category)` is true.

  It then performs the action through `TopicStatusUpdater`, `PostDestroyer` or `PostRevisor` *as that actor*, so the normal Guardian checks limit the powers to category moderation. Moves must land inside the bridge tree. Anything else is rejected.
- **Flags (FR-035)**:
  - A `flag_created` on a mirrored post sends `flag_created` with `{post_ref, flag_type, message?}`. The receiver creates a `ReviewableFlaggedPost` through `PostActionCreator` as the **shadow or linked flagger**, using `Discourse.system_user` when the flagger is unknown. The receiver records `mirrored_reviews(reviewable_id, bridge_id, origin_ref)`.
  - `reviewable_transitioned_to` (approved, rejected or ignored) on a mirrored reviewable sends `review_resolved`. The receiver resolves its matching reviewable only through the `mirrored_reviews` lookup on the same bridge. It transitions with `perform(system_user, :ignore_and_do_nothing | :agree_and_keep)`, following the outcome mapping in [contracts/delivery-events.md](./contracts/delivery-events.md).
- **Alternatives considered**: Granting partner moderators a site-level moderator flag (rejected: it breaks the trust boundary). A custom Reviewable type (rejected: the native flag queue is what moderators already use).

## R-11 Bridge tree, restricted subcategories and topic-to-bridge binding (FR-009, FR-011, FR-012, FR-015)

- **Decision**: `BridgeScope.in_tree?(bridge, category)` is true when `category` is the bridged category, or a descendant (at most 2 levels deep, given `max_category_nesting`), **and** one of these holds:
  - its read-group set is a superset of the bridged category's read set, in the "not stricter" sense: everyone who can read the parent can read the child; or
  - `bridge_included_categories` lists it explicitly.

  This is computed from `CategoryGroup` rows and `read_restricted`.
- **Topic binding**: `mirrored_topics.topic_id` is unique (FR-011). A topic gets a row when it is first sent or received on a bridge. When a topic moves into another bridge's tree, its existing binding wins (edge case). If it has left its own bridge's tree, it stays unmirrored.
- **Offered categories (FR-012)**: `categories.custom_fields["community_links_offered"]` (an admin-controlled boolean). The default is computed: a category is offered when `!read_restricted` (anonymous-readable) and not explicitly opted out. `GET /community-links/categories` requires a signature (a GET with the signature computed over `"GET\n#{path}\n#{sent_at}"` and a `sent_at` header within 5 min).
- **Alternatives considered**: Including every subcategory automatically (rejected by security decision 7).

## R-12 Local HTTP API style (JSON:API Kit question)

- **Decision**: The admin, bridge and user endpoints use conventional Discourse controllers (`::ApplicationController` subclasses in the engine) that call services, use `ActiveModel::Serializer` serializers, and return JSON. The federation endpoints are bespoke and signed. **The JSON:API Kit is not used and not changed.**
- **Rationale**: The Kit is still in development by its owner (CODEOWNERS `@Flink` and `@discourse/dev-xp`). Its request pipeline does not cover raw-body HMAC authentication, which the federation endpoints need. The admin endpoints are internal to the plugin UI. Using the Kit only for the admin endpoints would be optional, and it is deferred to avoid coupling to an evolving framework. No Kit change is requested, so no owner approval is needed.
- **Alternatives considered**: Kit resources for links and bridges (possible later, but not needed for v1).

## R-13 UI placement and conventions (FR-005, FR-027, FR-028, FR-043, FR-046, FR-047)

- **Admin**: `add_admin_route "discourse_community_links.title", "discourse-community-links", use_new_show_route: true`, with tabs **Links** and **Activity**.
  - The Links tab uses `DPageSubheader` with an "Invite partner" action, and a `d-table` that shows title, base URL, status, bridges, and last success in and out.
  - A link detail view shows its bridges, private-host approvals (pending and approved), rotate and remove actions, and the handle.
  - Accepting a code is a FormKit form: paste the code, preview, then confirm.
  - The Activity tab shows per-link daily in/out counts, failures with the last error, median latency, dropped held changes, and cancelled deliveries.
- **Bridge managers**: A connector in the category settings (`category-custom-settings` outlet) lists bridges for the category, with propose (FormKit: link, partner category from a signed fetch, direction), accept, pause, resume and remove actions, the partner-mod requests, and the opt-in list of restricted subcategories.
- **Users**: A "Community links" section in account preferences, with account links (start, revoke) and per-link email-suggestion opt-in.
- **Display**:
  - The "via <Partner>" badge is a poster decoration (serializer field `community_links_via` on `PostSerializer`, preloaded per topic view to avoid N+1).
  - "Member of <Partner>" appears on the user card and profile through `add_to_serializer(:user_card, …)`, with a link to the partner profile URL (built from the link base URL and the remote username, never a raw partner URL).
  - The end-of-sharing notice appears above the topic footer for topics whose bridge or link has ended.
- **Conventions**: ui-kit `d-*` components, FormKit, BEM (`.community-links-badge`, `.community-links-notice`), translatable sentence-case strings, and `.skills/discourse-admin-ui` and `.skills/discourse-frontend-conventions`.

## R-14 Pause, removal and end of sharing (FR-010, FR-042, FR-043, edge "Bridge removed while deliveries are in flight")

- **Decision**:
  - **Link removal** (`Links::Remove`), in one transaction:
    - The link status becomes `removed` with `removed_at`.
    - All bridges become `removed`.
    - Outbound `pending`/`held` rows become `cancelled`.
    - A one-off `link_removed` delivery is enqueued. It is the only event allowed on a removed link, and it is signed with the current secret. Sending it is best effort with retries for 24 h.
  - The **inbox rejects every delivery** for a removed link (410 `scope: link`) whatever its timestamps. On receiving a valid `link_removed`, the partner performs the same local removal without echoing it back.
  - **Bridge removal**: the same, scoped to the bridge, with the `bridge_removed` event.
  - **Read-only for remote authors (FR-043)**: Shadow users and partner-origin edits are refused because the bridge is not active. Local members can keep replying on their own site. Those replies are no longer sent.
  - The notice "This conversation was shared with <Partner> until <date>" is rendered from `mirrored_topics → bridge.ended_at`.
- **Alternatives considered**: The 72 h grace for late deliveries (PRD), rejected by security decision 5.

## R-15 Backfill (story 2 scenario 1, open question 2)

- **Decision**: `Bridges::Accept` enqueues `BackfillBridge` for each allowed send direction on the sending side. It selects the latest `community_links_backfill_topics` topics in the tree, closed topics included, using the same visibility filter as R-05. For each topic it enqueues `topic_created` followed by its posts in order (`find_each`), then the current status. A setting value of 0 skips backfill.

## R-16 Testing strategy

- **Decision**:
  - **Unit specs**: `Signer`, `HandshakeCrypto` (both sides derive the same secret; a different code salt gives a different secret), `SafeFetcher` (WebMock plus stubbed resolver: forbidden ranges, redirect host checks, a hop cap of 3, http only for approved hosts), and `BridgeScope`.
  - **Service specs**: every service, using the `.skills/discourse-service-authoring` matchers.
  - **Request specs**: inbox and categories (signature, replay, size, rate limit, 410), plus the admin and user endpoints (Guardian denial for non-admins and category moderators).
  - **A security spec suite** mapped to SC-005: each crafted delivery yields "no change".
  - **System specs with page objects**: link invite and accept (the partner side is simulated by stubbing `PartnerClient`), bridge proposal, badge and notice rendering.
  - **QUnit**: component tests for the badge, the notice and the forms.
  - **Two-site end-to-end**: The CI suite has no multi-host harness, so SC-002 is checked by a spec that runs a "loopback" partner. It captures outbound bodies with WebMock and feeds them into a second link fabricated on a separate test category tree, then asserts that the two topics match.

---

All Technical Context items are resolved, and no `NEEDS CLARIFICATION` remains.
