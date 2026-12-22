# Research: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so each decision below was made from the spec, the existing code and the repository rules (`CLAUDE.md`). Each one is recorded here for review.

## Existing code surveyed

| Area | Location | Relevant finding |
|------|----------|------------------|
| Embed iframe | `app/controllers/embed_controller.rb`, `app/views/embed/*.erb`, `app/views/layouts/embed.html.erb` | Server-rendered ERB. `comments` builds a `TopicView` with `current_user` and calls `discourse_expires_in 1.minute`. CSRF is skipped for the whole controller. `X-Frame-Options` is removed in `prepare_embeddable` |
| Host-side script | `public/javascripts/embed.js` | Builds the iframe URL from `DiscourseEmbed`, listens to `postMessage` for resize/scroll, and checks the origin against `discourseUrl` |
| Iframe script | `frontend/discourse/scripts/js/embed-application.js` | Plain JS (not Ember). Sends height to the parent and polls `/embed/status` |
| Hosts | `app/models/embeddable_host.rb`, `Admin::EmbeddableHostsController`, `frontend/discourse/admin/components/admin-embedding-host-form.gjs` | Columns `host`, `allowed_paths`, `class_name`, `category_id`, `user_id`. `record_for_url` matches host + path regex. Staff actions `embeddable_host_create/update/destroy` exist |
| Articles | `app/models/topic_embed.rb`, `lib/topic_retriever.rb` | `topic_embeds` has **no host reference**. `import` resolves the host with `record_for_url` but does not store it. `find_remote` already uses `FinalDestination` with `validate_uri: true` |
| Anonymous cache | `lib/middleware/anonymous_cache.rb` | `cacheable?` = threshold > 0, no auth cookie, GET, … It is keyed on things like `key_embed_referer` but knows nothing about custom auth headers |
| Moderation | `lib/guardian.rb#is_category_group_moderator?`, `topic_guardian.rb#can_perform_action_available_to_group_moderators?`, `post_guardian.rb#reviewable_post_scope`, `Reviewable.viewable_by` | Group moderation is category-wide (`category_moderation_groups`). 17 call sites of `is_category_group_moderator?` across `lib/guardian*`, `new_post_manager.rb`, `topics_filter.rb`, `validators/post_validator.rb`, `post_serializer.rb` |
| SSRF | `lib/final_destination/ssrf_detector.rb` | Global `PRIVATE_IP_RANGES` + `blocked_ip_blocks`. `allowed_internal_hosts` bypasses *all* checks for a host name. There is no per-call allowance |
| Feed parsing | `plugins/discourse-rss-polling` (reference only) | Core has no feed poller. The `rss` gem is in `Gemfile` (`require: false`) |
| Encryption | — | Core has no ActiveRecord encryption configuration. Only cookie-jar encryption is used |
| JWT | `Gemfile.lock` | `jwt 3.3.1` present transitively, used by bundled plugins |
| Posting | `lib/post_creator.rb:173` | `skip_guardian` option exists and skips only the `can_create?(Post, topic)` check |

---

## R1. Reader token format and verification

- **Decision**: Use a compact JWS (JWT) signed with **HS256** using the host's sign-in key. Verify it with the `jwt` gem, which becomes a direct `Gemfile` dependency (the version is already locked). Pass `algorithms: ["HS256"]` explicitly. Reject `none`, every asymmetric algorithm and any `kid` header. Claim rules:
  - `host`, `sub`, `email`, `iat` and `exp` are required. `name` and `avatar_url` are optional. `sub` is ≤ 255 characters. `email` must be valid by `EmailValidator`.
  - `host` must equal `embeddable_hosts.host` case-insensitively. That host must also be the host that owns the article (`topic_embeds.embeddable_host_id`) or, when no topic exists yet, the host that `record_for_url(embed_url)` resolves to.
  - `exp > now`, `iat ≤ now + 60s`, and `exp - iat ≤ embed_reader_token_max_age_hours`.
  - The signature must verify with the current key. If it does not, it may verify with the previous key while `previous_signin_key_expires_at > now`.
- **Rationale**: HMAC is the simplest scheme for CMS teams: every language has a JWT library, and existing DiscourseConnect integrators already use HMAC. The `jwt` gem avoids hand-rolled crypto and constant-time comparison mistakes. Pinning the algorithm prevents algorithm-confusion attacks.
- **Alternatives considered**: (a) Asymmetric RS256/EdDSA with a JWKS URL. Stronger, but it needs an outbound fetch of the host's key and more setup. Deferred. (b) Hand-written HMAC verification over a custom format. Rejected because it would be a non-standard format and riskier. (c) Re-use DiscourseConnect payloads. Rejected because they are tied to site-wide SSO and redirects, while the embed needs a per-host format that works without a redirect.

## R2. How the token reaches the iframe without third-party cookies

- **Decision**: The host page sets `DiscourseEmbed.readerToken` (string) or `DiscourseEmbed.getReaderToken` (function → `Promise<string|null>`). When the iframe signals `discourse-ready`, `embed.js` sends `{type: "discourse-reader-token", token}` with `iframe.contentWindow.postMessage(msg, discourseOrigin)`. The iframe accepts the message only if `event.source === window.parent`. It then calls `POST /embed/reader-session` with the token in the JSON body and receives an opaque session token. It keeps that token **in memory only** and sends it on later requests as the `Discourse-Embed-Session` header.
- **Rationale**: This satisfies FR-005. No cookie is used, so ITP/ETP do not interfere. Tokens never appear in URLs, so they cannot leak into logs, `Referer` headers or the anonymous cache key. The receiving origin is fixed by `targetOrigin`.
- **Alternatives considered**: (a) Token in the iframe `src` query string. Rejected: it leaks into logs and Referer, and it would vary the cache key. (b) A partitioned cookie (CHIPS). Not supported in all target browsers, and it would still be a cookie that needs CSRF handling. (c) The Storage Access API. FR-005 forbids the prompt.

## R3. Embed session vs. forum login

- **Decision**: Add the `embed_reader_sessions` table. Each row holds the SHA-256 hash of a 32-byte random token, `embeddable_host_id`, `user_id`, `embed_reader_link_id` and `expires_at` (= the reader token's `exp`). `EmbedController#embed_reader` looks up the header, the host and the expiry, and checks that the link is active. It never touches `current_user`, `log_on_user` or `UserAuthToken`. Every iframe endpoint works out the article's host and requires `session.embeddable_host_id == host.id` (FR-011).
  - **Revoke immediately** deletes all of the host's sessions with `delete_all` and clears the previous key.
  - Removing or changing a team deletes the host's sessions. Deleting a host deletes them through the FK `ON DELETE CASCADE`.
  - Suspending a user, or making them inactive, makes `embed_reader` return nil.
  - A daily job (`CleanupEmbedReaderSessions`) deletes expired rows.
- **Rationale**: The PRD wants sessions to be revocable, which a bare JWT cannot be. Keeping the session apart from `current_user` keeps any forum-wide action (preferences, PMs, admin) out of reach of an embed reader, by construction.
- **Alternatives considered**: (a) Verify the JWT on every request. Cheap, but not revocable, and it would re-run the account linking logic on every request. (b) Issue a real `UserAuthToken`. Rejected: that is a forum login (violates FR-011) and would expose all APIs.

## R4. Caching (FR-023, SC-003)

- **Decision**:
  - Visitor `GET /embed/comments` behaves as today: `discourse_expires_in 1.minute` plus the anonymous cache.
  - Signed-in views are fetched by the iframe JS as `GET /embed/comments?…&fragment=1` with the session header.
  - `Middleware::AnonymousCache::Helper#cacheable?` returns `false` (no lookup, no store) whenever `HTTP_DISCOURSE_EMBED_SESSION` is present. `EmbedController` does not call `discourse_expires_in` when an `embed_reader` exists, and sets `Cache-Control: private, no-store` and `Vary: Discourse-Embed-Session`.
  - The members-only teaser is the visitor rendering of a restricted article. It contains only the count, so caching it for visitors is safe.
- **Rationale**: Visitor traffic is the load that must be absorbed (SC-003, 40k views/min). Only signed-in readers bypass the cache. The bypass sits in the middleware because the controller runs too late to stop a cached visitor page from being *served* to a signed-in reader.
- **Alternatives considered**: (a) Add the session to the cache key. Rejected: it would turn the cache into per-user storage that is never hit. (b) Drop the cache for the comments endpoint. Rejected because of SC-003.

## R5. Account resolution and linking (FR-006 – FR-010, edge cases)

- **Decision**: `EmbedConversations::StartReaderSession` runs these steps in order:
  1. Verify the token (R1). Apply the rate limits (R14).
  2. Look up `EmbedReaderLink` by `(embeddable_host_id, external_id = sub)`. If it exists and is `host_created` or `confirmed`, use `link.user`, whatever the email claim says (FR-006). If it is `pending`, answer `pending_confirmation`.
  3. If there is no link, look up the user by email (`UserEmail`, primary or secondary):
     - **None** → create the user through the normal `User` creation path: email marked confirmed, `active: true`, a username from `UserNameSuggester.suggest(name.presence || email)`, and `name` from the token. `must_approve_users` is still respected: an unapproved account gets a session but `reader_can_post` fails until a moderator approves it, so the host cannot get around approval. Then create a link with status `host_created`.
     - **Staged user** → unstage it as `User#unstage!` does during signup, then create a `host_created` link.
     - **Anonymous-mode shadow user** → never link it (treat as visitor).
     - **Existing real user** → create a `pending` link with a single-use confirmation token (stored as a SHA-256 hash, valid 24 h), send the `embed_link_confirmation` email through `Jobs::CriticalUserEmail`, and return `pending_confirmation`. This applies even if the email already belongs to another host's link: the new link does not replace the old one.
  4. Avatar (FR-010): when the link is created, or `avatar_url` differs from `link.last_avatar_url`, enqueue `Jobs::DownloadAvatarFromUrl` (existing job, which uses `FinalDestination` via `UserAvatar.import_url_for_user`) and store `last_avatar_url`. On failure the existing avatar is kept.
  5. Refuse if the user is suspended or inactive, or if `!user.guardian.can_see?(article topic)` for members-only content. The session is still issued in that last case, because the reader is signed in but sees the teaser.
- Confirmation paths:
  - `GET /embed/link/confirm/:token` renders a confirm page. Its `POST` (CSRF-protected, first-party) confirms the link. A GET alone never confirms, so mail-scanner prefetch cannot confirm a link.
  - Alternatively, the signed-in owner approves pending links under **Preferences → Account → Connected sites** (`Users::EmbedReaderLinksController`).
- **Rationale**: This follows the spec's Assumption 1. Any host team can mint tokens with any email, so automatic linking would let a host take over accounts.
- **Alternatives considered**: (a) Re-use `EmailToken` with a new scope. Possible, but `EmailToken.confirm` has signup side effects (activation, reviewable handling). A dedicated token on the link is narrower. (b) Silently create a second account. Forbidden by FR-008 / SC-004.

## R6. Members-only articles (FR-021, FR-022)

- **Decision**: In `EmbedController#comments`, build `TopicView` with `embed_reader&.user` (or `current_user` when a first-party cookie exists, as today). If the topic's category is `read_restricted` and the guardian cannot see the topic, render `_members_teaser.html.erb`. It shows only the comment count (`topic.posts_count - 1`, read without loading posts) and the "Members can join this conversation" text. It shows no usernames, avatars or excerpts. Permissions are evaluated on every request against current group membership, so changes apply on the next load.
- **Rationale**: Today the anonymous `TopicView` raises `InvalidAccess` and an error page is shown, so the teaser is a small, safe change.
- **Alternatives considered**: Hide the count too. Rejected: the spec explicitly shows the count.

## R7. "Open full discussion" hand-off (FR-012, FR-009)

- **Decision**:
  1. `POST /embed/handoff` (session header, body `{topic_id}`) checks that the topic is the host's article and readable by the reader. It stores a 32-byte nonce in Redis as `embed_handoff:<sha256>` → `{user_id, topic_id, host_id}` with `EX 60`, and returns `{url: "/embed/handoff/<nonce>"}`.
  2. The iframe opens it with `window.open(url, "_blank", "noopener")`, a first-party top-level navigation.
  3. `GET /embed/handoff/:nonce` atomically `GETDEL`s the nonce. If the user is not staff, has no 2FA or security key, is active and not suspended, and no *different* user is already signed in, it calls `log_on_user` and redirects to the topic URL. Otherwise it just redirects to the topic, where the normal login applies.
  4. The iframe button is always a link to the topic URL. JS upgrades it to the hand-off only when a session exists.
- **Rationale**: This works without third-party cookies, because the login cookie is set in a first-party context. The nonce is single-use, expires in 60 seconds and is bound to a topic.
  - The remaining risk is login CSRF: an attacker could make a victim open the attacker's hand-off URL. It is limited by the 60 s TTL and by never switching away from an already signed-in user. It is accepted and recorded.
  - Using `GET` is necessary because `window.open` cannot POST cross-context without a form. A form POST to the forum origin from the iframe would work but adds complexity for little gain.
- **Alternatives considered**: (a) Set a cookie from the iframe. Blocked by 3PC rules (spec Assumption). (b) Re-use the `email_login` token flow. Rejected: it is email-scoped and has a confirmation page.

## R8. Posting, editing and deleting comments (FR-015 – FR-020)

- **Decision**: Use `Service::Base` services.
  - `CreateComment`: contract `topic_id` (integer) and `raw` (string). Models: `session`, `host`, `topic`. Policies:
    - `commenting_enabled` (flag and host setting),
    - `topic_is_host_article` (`TopicEmbed.where(topic_id:, embeddable_host_id: host.id)`, not deleted),
    - `topic_open` (not closed, archived or deleted; regular archetype),
    - `reader_can_see_topic`,
    - `reader_can_post` (not silenced or suspended, trust level ≥ `embed_comment_box_min_trust_level`).
  - Step: `NewPostManager.new(user, topic_id:, raw:, skip_guardian: true, via_embed: true).perform`. This keeps length, rate-limit, watched-word, Akismet-style spam hooks and approval rules (FR-017). Only the category create-post check is skipped, and only after the policies above pass.
  - The result is either the new post or `enqueued` (pending review), and is passed back to the client.
  - `UpdateComment` / `DestroyComment` check the same host-article and open-topic policies, plus `reader.guardian.can_edit?(post)` / `can_delete?(post)` (own post, forum time limits). They call `PostRevisor` / `PostDestroyer`.
  - After success the client re-fetches the fragment (FR-018). The reader's fragment is never cached (R4), so their new post shows at once.
- **Rationale**: This reuses all of the existing safety rules. Policies make each refusal map to a translatable message.
- **Alternatives considered**: Calling `PostCreator` directly. Rejected: it would bypass `NewPostManager` review and approval handlers.

## R9. Host team and scoped moderation (FR-024 – FR-034)

- **Decision**:
  - Add `embeddable_hosts.group_id` (nullable FK, `ON DELETE SET NULL`). It is validated as `!group.automatic?`.
  - Add the `EmbedHostGuardian` mixin:
    - `embed_host_ids_managed` (memoized: hosts whose `group_id` is in the user's group ids; empty unless the flag is on),
    - `can_manage_embeddable_host?(host)` (admin or team member),
    - `is_embed_host_moderator?(topic)` (`topic.topic_embed&.embeddable_host_id` is in the managed ids and the topic is visible to the user),
    - `embed_host_moderated_topic_scope` (SQL `topics.id IN (SELECT topic_id FROM topic_embeds JOIN embeddable_hosts … WHERE group_id IN (:group_ids))`).
  - Add a helper `is_topic_group_moderator?(topic)` = `is_category_group_moderator?(topic.category) || is_embed_host_moderator?(topic)`. Change every **topic-level** call site to use it (`can_review_topic?`, `can_perform_action_available_to_group_moderators?`, post guardian hide/delete/edit checks, `NewPostManager`, `PostValidator`, `PostSerializer`). Category-level call sites (category settings, `topics_filter` category scopes) stay unchanged.
  - Extend `reviewable_post_scope` and `Reviewable.viewable_by`: OR the host-moderated topic scope into the category-moderator clause, and allow `user.embed_host_moderator?` through the early return.
  - The review queue user menu badge counts use the same scope.
  - Rights are always computed from the current `group_id`, so FR-032 holds with no extra work.
  - Unlisting uses `can_toggle_topic_visibility?`. Pinning uses `can_pin_unpin_topic?`, which is an alias of the group-moderator check.
  - PII (FR-033): emails and IPs are already gated by `can_see_emails?` / `can_see_ip?` (staff only). Reviewable serializers are audited and get specs so that host team members never receive `email` or `ip_address`.
- **Rationale**: This follows the spec's Assumption on moderation scope. Moderation is attached to the article topic, so changing the host's category never widens it.
- **Alternatives considered**: (a) Add the team to `category_moderation_groups` for the host's category. That is the PRD's approach and was rejected by the spec. (b) A per-topic moderators table synced on import. Rejected: it duplicates `topic_embeds` and must be kept in sync whenever the team changes.

## R10. Linking articles to hosts (`topic_embeds.embeddable_host_id`)

- **Decision**:
  - Add a nullable `embeddable_host_id` FK (`ON DELETE SET NULL`), with the index created concurrently.
  - `TopicEmbed.import` sets it from the `eh` it already resolves. The feed importer passes the host explicitly.
  - Existing rows are backfilled by `Jobs::Onceoff::BackfillTopicEmbedHosts`, which runs `find_each` over the NULL rows and calls `EmbeddableHost.record_for_url(embed_url)`.
  - Rows that match no host stay NULL. Such topics get no commenting and no team moderation.
- **Rationale**: The backfill needs Ruby regex matching (`allowed_paths`), so it cannot be a SQL migration. Running it in a job keeps the deploy fast, in line with `.skills/discourse-migration`.
- **Alternatives considered**: Match at runtime (rejected, see Complexity Tracking in the plan).

## R11. Sign-in key storage and rotation (FR-027, FR-029)

- **Decision**:
  - `EmbedConversations::KeyEncryptor` wraps `ActiveSupport::MessageEncryptor` with a 32-byte key from `Rails.application.key_generator.generate_key("embeddable_host_signin_key", 32)` (aes-256-gcm).
  - Columns: `signin_key_ciphertext`, `previous_signin_key_ciphertext`, `previous_signin_key_expires_at`, `signin_key_rotated_at`.
  - `EmbeddableHosts::RotateKey` generates `SecureRandom.urlsafe_base64(48)`, moves the current key to previous with a 1 h expiry, and returns the plaintext **once** in the response.
  - In `revoke` mode it also clears the previous key and deletes the host's sessions.
  - The staff log records the action with `details: "rotated"` or `"revoked"` and never the key. Serializers never expose ciphertext. `filter_parameters` gains `signin_key`.
- **Rationale**: Core has no ActiveRecord encryption configuration, and adding one is a cross-cutting change. A derived key keeps secrets unreadable in DB dumps and backups. HMAC verification needs the plaintext, so the key cannot be stored as a hash.
- **Caveat recorded**: rotating `secret_key_base` makes existing keys unreadable. Hosts must then rotate their key, and a problem check reports undecryptable keys.
- **Alternatives considered**: Rails `encrypts` (needs global key configuration, out of scope). Plaintext column (violates FR-029).

## R12. Article feed polling (FR-035 – FR-038)

- **Decision**:
  - `Jobs::EmbedFeedsPoll` is scheduled `every 1.minute`. It returns early when the flag is off. It selects hosts with `feed_url` set and `feed_last_checked_at IS NULL OR < now - embed_feed_poll_minutes`, and enqueues `Jobs::EmbedPollHostFeed(host_id)` for each, guarded by a `DistributedMutex` per host.
  - The job fetches through `FinalDestination` with `validate_uri: true`, `max_redirects: 5` and per-hop validation (redirects are followed by `FinalDestination#get`). It reads the body in chunks and aborts past 5 MB (status `too_large`).
  - `EmbedConversations::FeedParser`: Atom/RSS through `RSS::Parser.parse(body, false)`, sitemap through Nokogiri (`urlset/url/loc`; a sitemap index is ignored, so there is no backfill).
  - At most 100 entries **not already imported** are processed per check, newest first.
  - Entries whose link does not satisfy `EmbeddableHost.record_for_url(link) == host` are skipped.
  - RSS/Atom entries call `TopicEmbed.import(user, link, title, content, category_id: host.category_id, embeddable_host: host)`, which also updates changed entries. Sitemap entries call `TopicEmbed.import_remote(link, …)`.
  - The job stores `feed_last_checked_at`, `feed_last_status` (HTTP code or symbolic error), `feed_last_entry_count` and `feed_last_excerpt` (first 2,000 characters; NULL when the fetch was refused by SSRF protection).
- **Rationale**: This reuses the existing import, so updates and tags behave as today. A poll every minute with a per-host interval lets `embed_feed_poll_minutes` change without rescheduling.
- **Alternatives considered**: Depending on the bundled RSS polling plugin. Rejected: core cannot depend on a plugin, and that plugin has no host scoping.

## R13. Intranet hosts and SSRF (FR-028, FR-038, Story 7)

- **Decision**:
  - Add `FinalDestination::SSRFDetector.with_intranet_allowance(ranges:, hostnames:) { … }`, which sets a fiber-local allowance.
  - `lookup_and_filter_ips(name)` permits an IP when **all** of these hold:
    - an allowance is active,
    - `name` equals one of `hostnames` or is a subdomain of one,
    - the IP is inside one of `ranges`,
    - the IP is *not* in `ALWAYS_BLOCKED` (`127.0.0.0/8`, `::1/128`, `0.0.0.0/8`, `::/128`, `169.254.0.0/16`, `fe80::/10`, `100.100.100.200/32`, `fd00:ec2::254/128`),
    - the IP is not in `blocked_ip_blocks`.
  - Admin validation on `intranet_allowed_ranges` accepts only CIDRs that lie entirely inside `PRIVATE_IP_RANGES`, do not overlap `ALWAYS_BLOCKED`, and are no larger than /8 for IPv4 or /32 for IPv6.
  - The feed job and the import for that host's URLs run inside the block. `FinalDestination::HTTP` connects through `lookup_and_filter_ips` per hop, so redirects are covered.
  - Only admins can set `intranet` or `intranet_allowed_ranges`. The team serializer exposes `intranet` read-only.
- **Rationale**: `allowed_internal_hosts` would bypass every check for the name, including metadata. A scoped allow-list keeps the default protections in place and limits the relaxation to the host's own domain, as the spec's Assumption requires.
- **Alternatives considered**: A per-host `allowed_internal_hosts` entry (too broad). A thread-local "disable SSRF" flag (violates the CLAUDE.md TLS/SSRF rules).

## R14. Rate limiting (FR-014)

- **Decision**: Use `RateLimiter` in `StartReaderSession`:
  - `embed-session-ip:<ip>`, 30/min,
  - `embed-session-host:<id>`, 1,200/min,
  - `embed-account-create-host:<id>`, 60/hour,
  - `embed-account-create-ip:<ip>`, 5/hour.
  - The confirmation email is limited by `embed-link-confirm-user:<user_id>` to 3/day.
  - All limits are hidden site settings (`embed_reader_*_per_*`), so ops can tune them without a deploy.
- **Rationale**: These bound a misbehaving host (edge case "flood of new readers") without hurting the normal case. Comment posting already uses the forum's rate limits.

## R15. Host page UI and user-menu entry (FR-026, FR-027, Story 4)

- **Decision**:
  - Add Ember routes `embedding-hosts` (`/embedding`) and `embedding-host` (`/embedding/hosts/:id`) in the main app. They load data with plain `ajax` in `model()`.
  - The page uses `DPageHeader` and FormKit for settings.
    - The category field uses the existing category chooser restricted to `allowed_category_ids ∩ team-creatable`, computed server-side and sent as `selectable_categories`.
    - `d-table` shows the report. A key card shows the key once in a copyable field after rotation. A read-only feed status card shows the excerpt as `<pre>` text.
  - Add the **Embedding** item to `user-menu/profile-tab-content.gjs`, shown when `currentUser.can_manage_embed_hosts`. That attribute is added to `CurrentUserSerializer` and is true when the flag is on and the user is an admin or in any host team.
  - The admin form (`admin-embedding-host-form.gjs`) gains group (excluding automatic groups), intranet, ranges and allowed categories.
  - Connected sites live in preferences under Account.
- **Rationale**: Team members are mostly non-staff, so the page cannot live under `/admin`. This follows the ui-kit and FormKit rules in CLAUDE.md. No WarpDrive model is needed, because this is a single-screen, read-mostly resource.
- **Alternatives considered**: A WarpDrive `EmbeddableHost` model. Deferred: the admin side already uses a RestModel, and two models for one resource would add confusion.

## R16. Feature flag, admin notice and observability (FR-001, FR-002, FR-044)

- **Decision**:
  - Every new route and controller action begins with `raise Discourse::NotFound unless SiteSetting.embed_conversations_enabled`. `embed.js` messages are ignored by the iframe when the flag is off, so the iframe renders the visitor view (FR-001).
  - `commenting_enabled` defaults to false (FR-002).
  - Add `ProblemCheck::EmbeddableHostsWithoutTeam`, which reports when the flag is on and at least one host has `group_id IS NULL` (FR-044). It links to Admin → Embedding.
  - Metrics: `DiscourseEvent` triggers `:embed_reader_session_started`, `:embed_comment_created` and `:embed_handoff_used`, for success metrics (SC-002) without new tables.
- **Rationale**: Turning the flag off reverts behaviour without deleting data, as the edge cases require.

## Resolved unknowns summary

| Unknown | Resolved in |
|---------|-------------|
| Token algorithm / library | R1 |
| Getting identity into a cookieless iframe | R2, R3 |
| Signed-in caching | R4 |
| Linking existing accounts safely | R5 |
| Teaser for restricted articles | R6 |
| Forum hand-off without 3P cookies | R7 |
| Posting through forum rules without category permission | R8 |
| Scoped moderation implementation | R9, R10 |
| Encrypted key storage in core | R11 |
| Feed formats, limits and scheduling | R12 |
| Intranet SSRF relaxation | R13 |
| Rate limits | R14 |
| UI placement | R15 |
| Flag, notice, metrics | R16 |
