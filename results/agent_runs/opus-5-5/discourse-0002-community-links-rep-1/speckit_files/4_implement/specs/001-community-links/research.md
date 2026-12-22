# Research: Community Links

**Feature**: `001-community-links` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No stakeholders were available during planning; every open point below was decided by the planner and is recorded as Decision / Rationale / Alternatives. Nothing in Technical Context remains `NEEDS CLARIFICATION`.

---

## R1. Packaging and naming

- **Decision**: New bundled plugin `plugins/discourse-community-links`, Ruby module `CommunityLinks`, tables `community_links_*`, master switch `community_links_enabled` (default `false`). Engine mounted at `/community-links`.
- **Rationale**: The PRD says "ships as a bundled plugin, off by default". Layout copies `plugins/boards` (engine + `lib/<name>/engine.rb`, `config/settings.yml`, `admin/assets`). A plugin keeps the feature removable and lets core stay ignorant of it (CLAUDE.md: core must not name plugin features).
- **Alternatives**: Core feature (rejected: off-by-default optional feature, bigger blast radius); separate repo plugin (rejected: PRD requires bundled).

## R2. Site-to-site transport and authentication

- **Decision**: JSON over HTTPS. Each request carries `Community-Link-Id` (shared link UUID), `Community-Link-Timestamp` (sender's send time, Unix seconds), `Community-Link-Delivery-Id` (UUID), and `Community-Link-Signature: v1=<hex HMAC-SHA256(secret, "v1\n" + link_id + "\n" + timestamp + "\n" + delivery_id + "\n" + method + "\n" + path + "\n" + sha256(body))>`. Verification uses `ActiveSupport::SecurityUtils.secure_compare`, tries the current secret then, if `secret_rotated_at` is < 24 h ago, the previous one. Send time must be within ±5 minutes of receiver time (re-signed on each retry); the delivery's `queued_at` (inside the body) must be ≤ 7 days old (FR-026). Inbox answers `202 Accepted` after durable insert.
- **Rationale**: Mirrors the existing web-hook HMAC style (`X-Discourse-Event-Signature: sha256=…` in `app/jobs/regular/emit_web_hook_event.rb`) but binds method, path, link, delivery id and time to prevent cross-endpoint and replay attacks. Short clock window + 30-day dedup + 7-day queue age gives replay protection that does not depend on trusting sender clocks for removal (FR-037 uses receive time).
- **Alternatives**: HTTP Message Signatures (RFC 9421) / ActivityPub-style asymmetric keys (rejected: heavier, no Ruby dependency in repo, symmetric secret is what the PRD specifies); mTLS (rejected: hosting complexity).

## R3. Handshake (FR-001, FR-003, FR-004)

- **Decision**:
  1. **Invite (site A)**: admin enters partner address + display name (+ optional handle, + optional "this partner is on a private network" approval). A creates `Link(status: pending, role: inviter)` and `Invitation(token_digest = SHA-256(token), intended_host, expires_at = now + 7 d)`. The code shown once is `dcl1.` + base64url(JSON `{v:1, u: A_base_url, l: link_uuid, t: token(32 random bytes)}`). Only the digest is stored.
  2. **Preview (site B)**: B decodes the code locally, fetches A's discovery document through `SafeFetcher` and shows title/logo/address. Nothing is persisted (spec: "before anything is stored"). Malformed codes are rejected locally.
  3. **Confirm (site B)**: B stores a 10-minute Redis nonce, then `POST {A}/community-links/v1/handshake/claim` with `{link_uuid, token, nonce, site: {site_id, base_url, title, …}}`.
  4. **Claim (site A)**: A atomically consumes the invitation (`UPDATE … SET consumed_at = now WHERE token_digest = ? AND consumed_at IS NULL AND expires_at > now`) — single use even if later steps fail. A checks that `site.base_url`'s host equals `intended_host`, then calls back `GET {intended base_url}/community-links/v1/handshake/verify?link=…&nonce=…` (through `SafeFetcher`) which B answers `200` only for its outstanding nonce. A then generates a fresh 32-byte `secret` and 32-byte `fingerprint_key`, activates the link, and returns them in the claim response. B stores the link as active.
- **Rationale**: The code alone cannot yield the secret (it is generated after claim and only sent to the verified intended address over TLS). The callback proves the claimant controls the intended address, so a leaked code used from elsewhere fails and burns the code. Atomic consumption gives single-use semantics.
- **Alternatives**: Secret derived from code (rejected by spec); X25519 key agreement (rejected: TLS already protects the response; adds key-management code with no extra protection against an attacker who can't intercept TLS); manual paste of a code in both directions (rejected: worse UX, SC-001).

## R4. SSRF policy and private-network hosts (FR-034, FR-035)

- **Decision**: Add to core `FinalDestination::SSRFDetector` a block-scoped policy:
  `FinalDestination::SSRFDetector.with_host_policy(allowed_private_hosts: [...], strict: true) { … }`, stored in `ActiveSupport::IsolatedExecutionState` (thread/fiber safe). In strict mode `host_bypasses_checks?` returns false (site-wide `allowed_internal_hosts`, CDN and own base URL do **not** bypass), and an IP passes if it is globally routable **or** (the hostname is in `allowed_private_hosts` **and** the IP is in an "approvable private" subset: `10/8`, `172.16/12`, `192.168/16`, `100.64/10`, `fc00::/7`). Loopback, link-local, `0.0.0.0/8`, `::`, `169.254.0.0/16` (incl. metadata) and `blocked_ip_blocks` are always refused. The plugin's `CommunityLinks::SafeFetcher` wraps every link fetch (discovery, handshake verify, offered categories, deliveries, uploads, logo) in this policy, uses `FinalDestination` with `max_redirects: 0`, follows up to 3 redirects itself, and for each hop: validates scheme (HTTPS required unless host is an approved private host), host ∈ link allow-list (partner base host + announced upload hosts for uploads; base host only otherwise), and `FinalDestination.new(url).validate_uri`. Connections are made with `FinalDestination::HTTP` (connect-time IP filtering).
- **Rationale**: CLAUDE.md requires `FinalDestination` and per-hop validation. Site-wide `allowed_internal_hosts` cannot be used (spec: approvals scoped to the link, must not change site settings) and its bypass would also allow loopback/metadata. A scoped API is generic (described by mechanism in core), small and testable.
- **Hosted sites**: setting `community_links_allow_private_hosts` (hidden, default `true`, overridable via `GlobalSetting`) hides private-host approval entirely where the hosting provider disallows it.
- **Alternatives**: Monkey-patch from plugin (rejected: fragile, hides security-relevant behaviour from core owners); add hosts to `allowed_internal_hosts` (rejected: violates FR-035).

## R5. Capturing outgoing changes

- **Decision**: Plugin hooks (all no-ops unless enabled and `EchoGuard` is not active):
  - `on(:topic_created)`, `on(:post_created)` → `topic.created` / `post.created`
  - `on(:post_edited)` (raw/title/tags via revision) → `post.edited` / `topic.edited`
  - `on(:topic_category_changed)` → `topic.edited` (in-tree move), `topic.left_bridge` (moved out), `topic.snapshot` (moved back in)
  - `add_model_callback(:topic, :after_commit)` on `saved_change_to_closed? / pinned_at / visible / archived` → `topic.status_changed` (core only fires `:topic_closed`, so a model callback covers pin/unlist/archive uniformly)
  - `on(:post_destroyed)`, `on(:post_recovered)`, `on(:topic_destroyed)`, `on(:topic_recovered)` → `post.deleted` / `post.recovered`
  - `on(:flag_created)`, `on(:reviewable_transitioned_to)` → `flag.created` / `flag.resolved`
  - `on(:post_moved)` treated as delete in source + create in destination when either topic is mirrored
  Hooks only record *which* object changed; `Jobs::CommunityLinks::BuildOutgoing` (enqueued after commit) builds the payload from fresh DB state so payloads never reflect rolled-back data.
- **Rationale**: Reuses existing, stable core events; after-commit building avoids phantom deliveries.
- **Alternatives**: Polling diffs (rejected: latency); web hooks framework (rejected: no per-link secret/ordering semantics, admin-visible config clutter).

## R6. Outgoing eligibility — audience viewpoint (FR-017)

- **Decision**: `CommunityLinks::Eligibility` decides per post/topic: topic archetype regular; topic category within the bridge's local tree; post `post_type == regular` (no whisper/small-action/moderator-action), not `hidden`, not deleted (except deletion events); category readable by the bridged category's audience — computed as "every group that can read the bridged root can read this subcategory" (or both are public, i.e. `everyone`), using `Category#secure_group_ids` / `category_groups`. A subcategory more restrictive than the root is treated as outside the tree. Payloads are built with a guardian for an anonymous user when the root is public, otherwise with a synthetic audience check (no elevated system guardian), and only raw Markdown, title, tags visible to that audience (`DiscourseTagging.filter_visible`) are included.
- **Alternatives**: `Guardian.new(Discourse.system_user)` (rejected: spec forbids elevated viewpoint); per-group guardian of an arbitrary member (rejected: member-specific permissions leak).

## R7. Ordering and consistency (FR-023, FR-025, SC-003)

- **Decision**: Each outgoing delivery has `ordering_key = "#{bridge_uuid}:#{origin_site_id}:#{origin_topic_id}"` and a per-key monotonically increasing `sequence` (stored on the sender's `mirrored_topics.last_sent_sequence`, incremented under row lock). Sender's deliver job sends deliveries in `(ordering_key, sequence)` order and never sends `n+1` before `n` is acknowledged. Receiver applies in sequence; on a gap it re-enqueues itself (30 s, max 10) and then applies anyway recording a warning. Missing-parent replies: same bounded retry (10 × 30 s) then `failed` (FR-025). For same-position ordering the **topic's origin site is authoritative**: after applying or creating a reply in an origin-owned topic it emits `post.positioned {post ref, position}` (origin `post_number`); the non-origin side sets `posts.sort_order` accordingly (core `TopicView` orders by `sort_order`).
- **Alternatives**: Vector clocks / CRDT (rejected: overkill for append-mostly threads); timestamp ordering (rejected: untrusted clocks).

## R8. Applying incoming deliveries and permission bypass (FR-019..FR-024)

- **Decision**: `InboxController` verifies, then `INSERT … ON CONFLICT (link_id, direction, uuid) DO NOTHING` into `community_links_deliveries` (status `received`) and enqueues `Jobs::CommunityLinks::ApplyIncoming` (critical queue). The job re-checks link/bridge state and direction (FR-011/FR-026/FR-037 — a link removed after acceptance into the inbox still allows already-received rows, per FR-037), resolves targets **only** through the bridge's `mirrored_topics`/`mirrored_posts` or `category_mappings` (any other reference → `rejected`, SC-006), then calls core APIs inside `EchoGuard.applying { }`:
  - create: `PostCreator.new(author, raw:, title:, category:, tags:, skip_validations: true, skip_guardian: true, created_at: <bounded to now>, custom_fields: nil)` after explicitly running author-independent checks: `WordWatcher` block list and `SiteSetting.max_post_length` (FR-022). Not `import_mode` — notifications, search, digests run normally (FR-020).
  - edit: `PostRevisor#revise!(author, {raw, title, tags, category_id}, skip_validations: true, bypass_rate_limiter: true)` after the same content checks.
  - status: `TopicStatusUpdater` with the acting mapped account; delete/recover: `PostDestroyer` / `PostDestroyer#recover`.
  - Receiver never uses partner-provided `cooked`; cooking and link previews happen locally (FR-024).
- **Rationale**: Grants posting rights only via the bridge (no group membership), skipping per-user limits while keeping site-wide protections.
- **Alternatives**: Add shadows to a group with create permission (rejected: FR-021 forbids group membership).

## R9. Identity: shadow accounts and confirmed matches (FR-027..FR-029)

- **Decision**:
  - Shadow account: `User(staged: true, active: false, approved: true)` with username from `UserNameSuggester.suggest("#{partner_username}.#{link.handle}")` (dot separator, normalised, suffixed on collision), `name` = partner display name, no email record (plugin registers `User` validation skip for shadows via `skip_email_validation`), avatar imported through `UploadImporter` (refreshed when the URL changes, at most daily). Login blocked: staged users cannot log in; plus plugin adds an `on(:before_auth)`-style check and `User#shadow_community_link?` used in Guardian to deny login/email.
  - Profile card: serializer addition `community_link_member_of {title, profile_url}` rendered via user card/profile outlets.
  - Fingerprint: `HMAC-SHA256(link.fingerprint_key, Email.downcase(primary_email))` hex. Sender includes the author's fingerprint in each author block; receiver stores local fingerprints in `community_links_email_fingerprints` (backfilled in batches on link activation, updated on `on(:user_updated)` with `email` change). Fingerprint key is per link and separate from the rotating secret, so fingerprints survive rotation and cannot be correlated across links.
  - Match: first match creates a `remote_author.match_state = proposed` and a notification (`Notification.types[:custom]` with plugin translation) to the local user linking to the confirm page. Confirm → `match_state = confirmed`, reattribute existing mirrored posts on that link via `PostOwnerChanger` in a job. Decline → `declined`, never asked again unless user starts it from preferences. Undo → back to shadow (future posts; existing posts reattributed back to shadow). Matched user suspended/silenced → attribute to shadow (spec edge case). Matching applies to staff users only with confirmation (same path).
  - Badge: post serializer `community_link_via` (partner title) added when the post has a `mirrored_posts` row with `origin_local = false`; preloaded per topic view to avoid N+1.
- **Alternatives**: Automatic matching (rejected by spec); plain SHA-256 of email (rejected: dictionary/correlation).

## R10. Secrets at rest

- **Decision**: `CommunityLinks::SecretBox` encrypts `secret`, `previous_secret` and `fingerprint_key` with `ActiveSupport::MessageEncryptor` keyed from `Rails.application.key_generator.generate_key("community-links-secrets", 32)`. Never serialized, never logged (`filter_parameters` adds `token`, `secret`, `fingerprint_key`).
- **Alternatives**: Plain column like `web_hooks.secret` (rejected: DB dumps/backups would expose the ability to forge deliveries); Rails `encrypts` (rejected: not configured anywhere in this codebase; would introduce new global key config).

## R11. Site settings (`plugins/discourse-community-links/config/settings.yml`)

- **Decision**:
  | Setting | Type / default | Notes |
  |---|---|---|
  | `community_links_enabled` | bool, `false`, client | validator: requires `enable_category_group_moderation`; admin UI shows prompt to enable it (FR-039) |
  | `community_links_max_links` | integer, `10`, min 1, max 50 | FR-002 |
  | `community_links_backfill_topics` | integer, `30`, min 0, max 200 | FR-015 |
  | `community_links_max_upload_size_mb` | integer, `25`, min 1, max 100 | FR-033 |
  | `community_links_allow_private_hosts` | bool, `true`, hidden, `shadowed_by_global` | hosting decision (R4) |
  All with `depends_on: [community_links_enabled]` except the master switch; area `community_links` for the plugin's filtered settings page. If group moderation is later disabled while bridges exist, an admin problem check (`register_problem_check`) warns (edge case).
- **Alternatives**: Per-link overrides for backfill/upload size (deferred: not required by spec).

## R12. Local admin/UI endpoints and the JSON:API Kit

- **Decision**: Conventional Rails controllers inheriting `::ApplicationController` (`requires_plugin`), `Service::Base` services, and `ActiveModel::Serializer`s, as used by most bundled plugins. The JSON:API Kit (owned by @Flink per `CODEOWNERS`) is **not changed** and not used for these endpoints.
- **Rationale**: The Kit is still being developed by its owner; nothing in this feature needs a Kit change, and the plugin UI's needs are simple CRUD + actions. Using conventional endpoints avoids coordinating with `@discourse/dev-xp`.
- **Alternatives**: Kit resources like `discourse-data-explorer` (viable later; would not need Kit changes, but adds resource definitions with no current benefit).

## R13. Bridge lifecycle and scope rules (FR-009..FR-015)

- **Decision**:
  - Managers: site admins always; members of the category's moderation groups (`category_moderation_groups`) only when `link.allow_category_moderators` is true (admin toggle per link).
  - Offered categories: category setting `community_links_offerable` (category custom field, editable by bridge managers for that category). Partner fetches the list with a **signed** `GET` (not public) — returns id, name, slug, parent path, readable-by-everyone flag.
  - One live bridge per local category (partial unique index on `category_id` where status ≠ removed); topic belongs to the bridge of its **nearest** bridged ancestor at first mirror and stays there (unique `mirrored_topics.topic_id`, FR-013).
  - Proposal → `bridge.proposed` control delivery; partner stores `status: proposed, proposed_by: partner`; acceptance → `bridge.accepted`; both create the partner-moderators group and attach it via `CategoryModerationGroup`, and start `BackfillBridge` for their send direction (latest N topics incl. closed, excl. deleted, eligible posts only).
  - Direction stored from each site's perspective (inverse on partner); enforced at build time (sender) and apply time (receiver).
  - Pause: either side, `bridge.paused`/`bridge.resumed`; while paused outgoing rows are `held`; hourly job drops held rows > 7 days old as `dropped` (visible on activity page).
  - Removal of bridge/link: `mirrored_topics.state = ended, ended_at = now`; notice rendered from that; outgoing pending rows `cancelled`; link removal sends signed `link.removed` (best-effort, single attempt + 3 quick retries) and flips status first so subsequent inbox requests are rejected immediately (410 Gone).
  - Partner responds `410 Gone` to deliveries for a removed bridge/link → local bridge (or link) marked removed (edge case).
- **Alternatives**: Allow multiple live bridges per category (rejected: conflicts with FR-013, multi-site rings are a non-goal).

## R14. Subcategory mapping (FR-012)

- **Decision**: Payloads carry `category_path`: list of `{remote_id, name, slug}` from bridged root (exclusive) to the topic's category. Receiver walks `community_links_category_mappings`; missing levels are created under the mapped parent with `Category` copying `category_groups` and `category_moderation_groups` of the mirrored root, respecting `SiteSetting.max_category_nesting` and a cap of 50 auto-created subcategories per bridge; beyond limits, file in deepest mapped ancestor (edge case). Created categories are recorded in the mapping so renames don't break mapping. Local subcategory creation needs no message — mapping is created lazily when the first topic arrives.

## R15. Media import (FR-033..FR-036)

- **Decision**: Payload lists `uploads: [{url, original_filename, sha1, filesize, short_url}]` referenced in raw. `Jobs::CommunityLinks::ImportUploads` (run synchronously within apply for small posts, otherwise deferred then revising the post with `skip_revision: true`) downloads each via `SafeFetcher` (allowed hosts: partner base host + announced upload hosts; HTTPS unless approved private host; max `community_links_max_upload_size_mb`; timeout 30 s), creates it with `UploadCreator.new(file, filename, for_site_setting: false).create_for(local_author.id)` honouring `authorized_extensions` and secure uploads, then rewrites raw references (`upload://short-url`, absolute URLs) to the local short URL. Failures leave the original link and append `{url, error}` to the delivery's `warnings`.
- **Alternatives**: Hot-link partner media (rejected: G6); proxy at view time (rejected: fails when partner goes away).

## R16. Activity, metrics and audit (FR-005, FR-040, FR-041)

- **Decision**: Activity page aggregates `community_links_deliveries` (30-day retention, daily prune job) with SQL: per day/direction counts by status, last error per failing event type, `percentile_cont(0.5)` of `completed_at - queued_at` per direction. `links.last_incoming_success_at`/`last_outgoing_success_at` updated on success for the list view. Audit via `StaffActionLogger#log_custom("community_link_<action>", {link_id, partner, bridge_id, category_id, …})` for: invite, accept, remove, rotate secret, approve/revoke private host, toggle category-moderator management, bridge propose/accept/pause/resume/remove, partner moderator approval. Custom types are translated in `server.en.yml`/`client.en.yml` (`admin.logs.staff_actions.actions`).
- **Alternatives**: Separate stats table (rejected: 30-day volume is small enough to aggregate on demand with indexes on `(link_id, direction, created_at)`).
