# Phase 0 Research: Community Links

All spec unknowns were resolved without stakeholder input. Each decision is recorded in the format Decision / Rationale / Alternatives. Items marked **verify** are implementation-time checks with a stated fallback.

## R-01 Delivery vehicle and delivery/ack model
- **Decision**: One signed JSON `POST /community-links/v1/inbox` per change. The receiver verifies the signature, inserts a `deliveries` row (unique `(link_id, delivery_id)`), enqueues `ApplyDelivery` in the `low` queue, and returns `202`. A `410` with `{"error":"bridge_gone"}` or `{"error":"link_gone"}` tells the sender to mark the bridge or link removed locally.
- **Rationale**: FR-023 requires ack-before-process, and FR-043 requires ≥20/s without hurting interactive traffic. The synchronous path is one HMAC plus one indexed insert.
- **Alternatives**: Applying inline (slow and blocks the web workers). A pull/poll model (misses the 30 s target and adds partner load). Webhooks to a message broker (new infrastructure).

## R-02 Handshake and the never-displayed secret
- **Decision**: X25519 key agreement through `OpenSSL::PKey.generate_key("X25519")`. Inviting site A makes an invitation holding a random token (stored as a SHA-256 digest only) and an ephemeral keypair (private key encrypted at rest). The code shown once is a base64url blob `{v, address, token, A_public_key}`. B decodes it, calls A's unauthenticated `preview` endpoint with the token to get title/logo/address, and shows them for confirmation. On confirm, B sends its public key, its address and the token to A. Both sides compute the shared secret, derive the link secret with HKDF-SHA256 (info = `community-links v1` + both site UIDs), and store it encrypted. The invitation row is consumed, so it is single use. It expires after 7 days.
- **Rationale**: Meets FR-003 to FR-005. The code carries A's public key, so a network attacker cannot substitute keys without the out-of-band code. Rotation (R-03) can reuse the same primitive.
- **Alternatives**: B generates the secret and sends it over TLS (the secret would be visible in transit logs and would depend on TLS alone). A pre-shared secret typed by humans (it would be displayed, which FR-005 forbids).

## R-03 Signature, replay and rotation
- **Decision**: Headers `X-CL-Link` (sender's `site_uid`), `X-CL-Delivery`, `X-CL-Timestamp`, `X-CL-Signature` = hex HMAC-SHA256 over `"v1\n{timestamp}\n{delivery_id}\n{sha256(body)}"`. The receiver compares with `ActiveSupport::SecurityUtils.secure_compare`, requires the timestamp to be within ±5 minutes, and rejects duplicate delivery ids for 30 days. Each retry is re-signed with a fresh timestamp and the same delivery id. Rotation stores `previous_secret` with `previous_secret_expires_at = now + 24h`. Verification tries the current secret first, then the previous one if unexpired.
- **Rationale**: FR-007, FR-023, FR-039. The timestamp window bounds replay of captured requests. Dedup bounds replay of ids. Removal is checked against local link state, never against claimed timestamps.
- **Alternatives**: Ed25519 per-site signatures (more key management, with no benefit once a shared secret exists). Bearer tokens (replayable and not body-bound).

## R-04 Private-network access scoped to approved hosts (FR-012)
- **Finding**: `FinalDestination::SSRFDetector` blocks private ranges unless the host is in the global `allowed_internal_hosts` site setting. `FinalDestination.with_url_policy` can only narrow what is allowed. FR-012 forbids changing site-wide settings, so the plugin cannot do this alone.
- **Decision**: Add `SSRFDetector.with_allowed_internal_hosts(hosts) { ... }`, a thread-local scoped allowance consulted by `host_bypasses_checks?`. It lifts only the built-in `PRIVATE_IP_RANGES` check, only for the exact hostnames given, and only inside the block. Admin-configured `blocked_ip_blocks` still apply. Redirect hops go through the same checks, so a redirect to an unapproved private host is refused. The plugin wraps every partner fetch (manifest, categories, uploads, avatars) in this block with that link's approved hosts, plus `with_url_policy` restricting fetches to the partner address and announced upload hosts.
- **Approval model**: Hosts announced by the partner that resolve to private addresses are listed at link time for explicit admin approval. A later-announced private host is held as `pending` and never fetched until approved. Each approval writes a staff action log entry. Public-address hosts need no approval.
- **Rationale**: This is the smallest core change that satisfies FR-012. It is default-off and scoped per call.
- **Alternatives**: Add hosts to `allowed_internal_hosts` (global, violates FR-012). Skip the SSRF checks in the plugin (unsafe). Block private hosts entirely (breaks the Northwind design-partner topology of intranet-style CDNs).

## R-05 Stable topic identity across moves (FR-018)
- **Decision**: Each site has a random `site_uid` (UUID in `PluginStore`, published in the manifest). A topic is globally keyed by `(origin_site_uid, origin_topic_id)`, and posts by `(origin_site_uid, origin_post_id)`. `mirrored_topics` and `mirrored_posts` map the key to the local record, with a unique index on local `topic_id` (one bridge per topic, FR-011). Outbound events for a mirrored topic are keyed on that record, not on its current category. A moved topic is therefore still replicated.
- **Rationale**: Domain changes do not break identity. Moves never split topics.
- **Alternatives**: Host-based keys (break on rename). Local ids only (collide).

## R-06 Moves out of / into the bridged tree
- **Decision**: A move inside the tree sends the category as a path relative to the bridge root and the receiver maps it, creating subcategories on first use. A move *out* of the tree sends `outside_tree: true` with no category, and the receiver leaves the topic where it is. The topic stays a mirrored topic, so replies keep joining it. A move back sends a path again.
- **Rationale**: A site cannot place content in a category it knows nothing about, and FR-014 only requires that the move be mirrored. Not splitting the conversation is the invariant.
- **Alternatives**: Remove mirrored status on exit (splits conversations, violates US3.4).

## R-07 Ordering per topic
- **Decision**: The sender stamps each delivery with `topic_key` and a per-link monotonic `seq` (the outbox row id). `ApplyDelivery` takes a `DistributedMutex` on `(link_id, topic_key)` and applies the lowest unapplied `seq` for that key, then chains the next. If a parent (topic or post) is absent, it re-enqueues itself up to 10 times at 30 s intervals, then marks the delivery `failed`.
- **Rationale**: FR-023 requires ordering per topic only. Global ordering would serialise unrelated topics.
- **Alternatives**: A single queue per link (limits throughput). Applying out of order with reconciliation (more complex).

## R-08 Echo prevention (FR-020)
- **Decision**: `CommunityLinks::Current.applying` is a thread-local flag set by the appliers. The outbound capture hooks (`DiscourseEvent` `post_created`, `post_edited`, `topic_status_updated`, `post_destroyed`, `post_recovered`, topic move and tag hooks) return early when it is set. A second guard checks `mirrored_posts.origin_site_uid`: a locally authored change to a remote-origin post is sent only when the editor is a real local user (the moderator-edit edge case). The applier's own writes never set that.
- **Rationale**: A flag alone breaks if an after-commit job re-fires the event, so the origin check backs it up.

## R-09 Shadow users (FR-027)
- **Decision**: A shadow member is a normal `User` created with `active: false`, `approved: true`, no `UserEmail` (created with `skip_email_validation`) and a random unusable password. It is identified by its `community_links_remote_users` row. Username is `<partner-username>.<link-handle>`, normalised by `UserNameSuggester` and made unique deterministically (suffix from a hash of `(link, remote user)`), then persisted and reused. A Guardian extension blocks private messages to them. They cannot log in or reset a password because they have no email and are inactive. Email jobs skip users without an email.
- **verify**: that `User` creation without a `UserEmail` passes validations and that the mailer paths tolerate it. **Fallback**: a staged-style account with an unroutable `@community-links.invalid` address plus an email-suppression hook.
- **Alternatives**: Using staged users (they require an email and show as "staged" in UI).

## R-10 Email-hash matching (FR-028/029)
- **Decision**: The partner sends `email_sha256` only for authors whose primary email is confirmed. The receiver hashes lowercase confirmed primary emails of candidates with `SHA2` in SQL (`UserEmail` primary, `User.active`, not staff, not suspended or silenced), requires exactly one candidate, and only when the link has `match_by_email = true`. Otherwise it uses a shadow user. Staff, suspended and silenced accounts are never matched.
- **Rationale**: Hashes are a probing risk. Making the match per-link opt-in, requiring confirmation on both sides, and refusing staff prevents impersonation.
- **Alternatives**: Salted or HMAC hashes (cannot be compared across sites without sharing the salt, so we would reuse the link secret. The spec fixes plain SHA-256, so this stays as a v2 note).

## R-11 Posting-rule bypass (FR-017)
- **Decision**: Call `PostCreator`/`TopicCreator` directly, not `NewPostManager`, so the approval queue never applies. Wrap in `RateLimiter.disable`. Narrow plugin patches keyed on `CommunityLinks::Current.applying` skip trust-level checks, slow mode, minimum length and new-user link limits. Upload type and size validation and silenced/suspended checks for matched users are explicitly not skipped. `skip_validations: true` is **not** used because it is too broad.
- **verify**: The exact validators to patch, by running a spec per rule in the spec's list.

## R-12 Moderator group (FR-031/032)
- **Decision**: On bridge activation, create a `Group` named `<category-slug>-partner-mods` (deduplicated), `visibility_level: staff`, `members_visibility_level: staff`, no owners, and a `CategoryModerationGroup`. The `ApplyPost` step reads `author.moderator` on each post, adds or removes the author's *local* account (shadow or matched) to or from the group, and never adds staff accounts. Bridge or link removal empties the group and deletes the moderation-group row. If `enable_category_group_moderation` is turned off later, an admin warning (`AdminDashboardData` problem check) is shown.

## R-13 Flags (FR-034)
- **Decision**: A flag on a mirrored post emits `flag.created` with `post key` and flag type only, with no reporter. The receiver creates or updates a `ReviewableFlaggedPost` on the mirrored post using the system user as the creator and a "flagged on partner site" reason. Resolving a reviewable on one side emits `flag.resolved`, and the other side performs the matching resolution through the normal reviewable action with the echo flag set.
- **verify**: Which reviewable API creates a reporter-less item cleanly. **Fallback**: a plugin `Reviewable` subclass for remote flags.

## R-14 Media (FR-035/036/037)
- **Decision**: On apply, collect `upload://`/URL references the sender listed in `uploads: [{url, sha1, filename, size}]`. The receiver downloads each through `FileHelper.download` with `follow_redirect: true`, max 3 redirects, a 30 s read timeout and the size cap, inside `with_url_policy` (partner address plus announced upload hosts) and `with_allowed_internal_hosts` (approved only). It creates the upload with `UploadCreator` (which enforces the file type rules) and rewrites the raw to the local `upload://` short URL. On failure it keeps the original URL and records `last_error`. For outbound secure/private uploads, the sender emits a URL on its signed `files` endpoint, which accepts only an HMAC-authenticated request from the partner, so nothing becomes publicly accessible.
- **Alternatives**: Hotlinking (violates SC-005). Including bytes in the delivery (large bodies would stall the inbox).

## R-15 Rendering (FR-019)
- **Decision**: The protocol has no `cooked` field. Receivers create posts from `raw`, so local cooking, oneboxes and link previews run through the normal pipeline. The inbox rejects unknown HTML-bearing fields by schema (allow-list of keys).

## R-16 Mentions (FR-022)
- **Decision**: A prepended `PostAlerter` extension drops group-mention notifications for posts whose author is a remote user (determined by the `mirrored_posts` origin). Individual user mentions are unchanged.
- **verify**: The exact method in `PostAlerter` to hook. Fallback is a `register_modifier`.

## R-17 Outbound retry, hold and pause
- **Decision**: Deliveries are rows with `status` `pending|held|delivered|failed|dropped`. `SendDelivery` retries on a schedule (1m, 2m, 5m, 15m, 1h, 3h, 6h, then every 6h) until `created_at + 7 days`, then sets `dropped` and records the failure. Pausing a bridge sets pending outbound to `held`, and `ReleaseHeld` on resume re-queues those younger than 7 days and drops the rest. A scheduled job purges deliveries older than 30 days.
- **Latency metric**: `delivered_at - created_at` stored, and the median is computed with `percentile_cont(0.5)`.

## R-18 Admin and category UI
- **Decision**: An admin route "Community links" registered through the plugin admin route API (links table, invite/accept wizard, link detail with rotate/remove/host approval, Activity page), following `.skills/discourse-admin-ui`. Bridge management is a section in the category settings page for bridge managers. It is built with ui-kit `d-*` components and FormKit. The "via <partner>" marker and the retired-topic notice use plugin outlets and serializer attributes added through the plugin API.
- **verify**: The category settings extension point available in `frontend/discourse/app`. **Fallback**: an existing plugin outlet in the category settings tabs, or a new generic outlet (a trivial core addition, to be flagged for review).

## R-19 Authorization and logging
- **Decision**: Admin endpoints require `current_user.admin?` through `Admin::AdminController`. Bridge endpoints use `guardian.can_manage_community_links_bridge?(category)` (category moderation group member or admin). Admin actions are logged with `StaffActionLogger#log_custom("community_links_<action>", details)`. Services expose Guardian policies.

## R-20 Core API use that is not a Kit concern
- **Decision**: The Kit is not used. The server-to-server protocol is a bespoke signed envelope, and the admin/category endpoints are plain Rails JSON controllers like the other plugins. If review later requests Kit-style admin endpoints, that needs coordination with `@discourse/dev-xp` and is out of scope here.

## R-21 Backfill
- **Decision**: On bridge activation, each side's `Backfill` service enqueues deliveries for its N most recent visible topics (by `bumped_at`, closed included, whispers/small actions/hidden excluded) in ascending creation order, each topic with all its posts, only in the send direction(s). It is skipped when N = 0.
