# Research: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Date**: 2026-12-23

This file records the technical decisions the spec left to planning (its Assumptions section defers token verification, session storage, comment caching and feed fetching). Each entry gives the decision, the reason, and what was rejected. Decisions were taken without a human to ask; the ones marked **Review** should be confirmed by the reviewer named in the PRD.

## Codebase findings that constrain the design

- **Existing embed stack is core, not a plugin.** `EmbedController` (`app/controllers/embed_controller.rb`) serves `/embed/comments`, `/embed/status`, `/embed/count`, `/embed/info` and `/embed/topics`. `EmbeddableHost` (`app/models/embeddable_host.rb`) holds host, category, owner `user_id`, tags and `allowed_paths`. `TopicEmbed` (`app/models/topic_embed.rb`) imports articles through `TopicEmbed.import`, which creates or updates the topic's first post.
- **The classic embed comment page is server-rendered ERB with no comment box.** `app/views/embed/comments.html.erb` renders posts only. Its host-side loader is `public/javascripts/embed.js`.
- **Anonymous page cache can leak restricted content.** `ApplicationController#discourse_expires_in` caches a response whenever `current_user` is blank and there is no `authentication_data` cookie. `AnonymousCache` keys `/embed/` requests by referer. A signed-in host reader whose session is an embed token (not a forum login) would look anonymous, so their response could be cached and served to other visitors. This is the main risk for FR-016 to FR-018 and SC-006.
- **`PostCreator` has a guardian bypass.** `lib/post_creator.rb` line 173 checks `guardian.can_create?(Post, @topic)` unless `skip_guardian` is passed. That is the hook for FR-010 (create-permission bypass), provided visibility and closed-topic checks are done in our own code first.
- **The `jwt` gem is already in the lockfile** (`jwt (3.3.1)` in `Gemfile.lock`, transitive only).
- **Feed parsing precedent exists.** The `rss` gem is bundled (`Gemfile`), `FeedItemAccessor` (`lib/feed_item_accessor.rb`) normalises RSS and Atom items, and `Nokogiri` is available. The separate `plugins/discourse-rss-polling` plugin imports feeds but is an optional plugin, so core cannot depend on it.
- **Moderation maps onto existing category moderators.** `CategoryModerationGroup` (`app/models/category_moderation_group.rb`, unique on `category_id, group_id`) is the existing mechanism that grants review-queue and moderation tools within one category. FR-024 and FR-025 can reuse it.
- **No ActiveRecord encryption is configured.** No `encrypts` declaration or `active_record_encryption` config exists in `app/`, `lib/` or `config/`.
- **Services and guardians.** Business logic lives in `app/services` with `Service::Base` (`lib/service.rb`). Guardian extensions live under `lib/guardian/*.rb` and are included into `lib/guardian.rb`.
- **Latest migration** is `db/migrate/20261127183845_index_notifications_by_reviewable_id.rb`. New migrations must follow `.skills/discourse-migration`.
- **Anti-features in core.** Core must not name plugins in comments or docs (CLAUDE.md), so all code comments describe mechanisms.

---

## D1. Build in core, behind one flag

- **Decision**: Implement in the core application (`app/`, `lib/`, `config/`, `frontend/discourse/app/`). Gate everything on `embed_conversations_enabled` (default `false`, area `embedding`). Feed checks, the comment box, host-page routes and new endpoints all check the flag.
- **Rationale**: The existing embed controller, `EmbeddableHost`, `TopicEmbed.import` and the `embedding` admin area are core. The spec ships behind a core setting and names the core admin area. SC-010 requires that sites without the flag see no change, which a flag check at each entry point satisfies.
- **Alternatives rejected**: A new plugin (would split the existing embed code across the boundary and cannot be turned on by a core setting). Extending `discourse-rss-polling` (not installed on every site; the feature needs it always available).

## D2. Reader token format and verification (FR-001, FR-002)

- **Decision**: Reader tokens are JWT with algorithm HS256, verified with the `jwt` gem using an explicit allowlist `algorithms: ["HS256"]`. The gem is promoted from transitive to a direct `Gemfile` entry at the already-locked version 3.3.1, so no new code is downloaded. Verification order: signature against the current key, then the previous key only while `previous_key_expires_at` is in the future; then `host` equals the embedded host; `iat` is not in the future; `exp - iat <= embed_reader_token_max_age_hours`; `exp > now`; `sub` and `email` are present. Comparison uses the gem's constant-time signature check.
- **Rationale**: "Standard HMAC-SHA256 signed token format" is JWT HS256. An explicit algorithm allowlist prevents `alg: none` and algorithm-confusion attacks. Using the locked gem avoids hand-rolled signature code.
- **Alternatives rejected**: Hand-rolled HMAC over base64 (the DiscourseConnect style, `lib/discourse_connect_base.rb`); it is not a standard token format and would require host WordPress snippets to implement a custom protocol. `ActiveSupport::MessageVerifier` (Rails-specific, not standard for host sites). Adding a new gem (unnecessary, since `jwt` is already locked).
- **Leeway**: no clock leeway on `iat`. The spec says a future `iat` is refused, so a leeway would contradict FR-002. Hosts are asked to keep their clocks within NTP tolerance (see quickstart).

## D3. Sign-in key storage and rotation (FR-021, Key Entities)

- **Decision**: Store the current key and the previous key on `embeddable_hosts` as ciphertext, encrypted with `ActiveSupport::MessageEncryptor` keyed from `Rails.application.secret_key_base`. Key generation uses `SecureRandom.hex(32)`. The raw key is returned once, when generated or rotated, and never serialised again. Rotation moves the current key to the previous slot and sets `previous_key_expires_at = now + 1.hour`. Only one previous key is kept.
- **Rationale**: HMAC verification needs the secret, so it cannot be stored as a one-way hash. The repo has no ActiveRecord encryption configuration, and `secret_key_base` is already a required secret for the application.
- **Risk**: If `secret_key_base` changes, stored keys become unreadable, and hosts must rotate. This is acceptable and is noted in quickstart.
- **Review**: Confirm that `secret_key_base` is present in every Discourse deployment (it is required by Rails). If operators do not keep it stable, move to ActiveRecord encryption with a configured key.
- **Alternatives rejected**: Plaintext storage (unacceptable for secrets). Storing keys in `SiteSetting` (site settings are client-visible metadata and are cached widely). A one-way hash (cannot verify HMAC).

## D4. Embed reader session: server-side, no cookie, no forum login (FR-007, Edge Cases)

- **Decision**: On a valid token, the server creates an **embed reader session** in Redis via `Discourse.redis` with an opaque random session id (`SecureRandom.urlsafe_base64(32)`). The key is `embed-reader-session:<id>` and the value holds `host_id`, `user_id` (the linked account), `token_exp`. The TTL is `token_exp - now`. The iframe keeps the session id in memory and sends it as the `X-Embed-Reader-Session` request header. Session lookup checks the stored `token_exp`, so a session ends at token expiry even if the TTL is longer. Session creation never sets a cookie and never creates a forum login (`log_on_user` is not called).
- **Rationale**: The spec requires that a rotation does not end sessions already in progress (Edge Cases, Assumptions), which rules out re-verifying the token on every request, since the previous key would then be refused after one hour. Server-side state keyed by session id supports that. Redis is already used for short-lived state, so it adds no table. Cookies are avoided because they are third-party in an iframe and would trigger the prompt the spec forbids.
- **Trade-off**: Redis eviction or restart ends sessions early; the reader then sees the visitor view and can re-sign in. The draft is kept in the iframe, so no text is lost (FR edge case, Story 1 AC7).
- **Alternatives rejected**: Stateless token re-verification on each request (conflicts with the rotation edge case). A database table for sessions (every comment page load would write or read a table; adds migration churn for short-lived data). Storing the token in a cookie (third-party cookie problem).
- **Review**: Confirm acceptance of Redis-backed sessions.

## D5. Token handoff from the host page (FR-001, FR-006)

- **Decision**: The host page sends the reader token to the iframe with `postMessage` (message type `discourse-embed:reader-token`), then the iframe posts it to `POST /embed/reader-session`, which returns the session id and expiry. The iframe re-sends the token after a reload; the host is responsible for re-supplying it. The host's `onSignInRequested` callback is invoked when the "Sign in to comment" button is clicked (FR-006). Origin checks: the iframe accepts messages only from the referrer host that matches `EmbeddableHost`.
- **Rationale**: Putting the token in the iframe URL would leak it to server logs and referrers. `postMessage` keeps it out of URLs.
- **Alternatives rejected**: Token in the query string (leaks). Token in a cookie set by the host (third-party cookie).

## D6. Caching: no shared caching for reader-specific responses (FR-016 to FR-018, SC-006)

- **Decision**:
  1. Requests carrying `X-Embed-Reader-Session` never call `discourse_expires_in`, so `AnonymousCache` never stores them.
  2. Those responses set `Cache-Control: private, no-store`.
  3. The unauthenticated count-only view of a restricted topic may be cached publicly, because it contains no comment text or usernames. It is generated through the existing anonymous path.
  4. Requests from a forum login already skip the anonymous cache through `can_cache_content?`.
  5. Per-reader visibility is computed on each request from the session's user (`Guardian`), so membership changes apply on the next load (FR-017).
- **Rationale**: Closes the leak described in the codebase findings. SC-005 (one rendering per minute at 40,000 views per minute) is met for public and count-only responses by the existing 1-minute anonymous cache, which those responses keep.
- **Review**: Confirm that count-only responses for restricted topics are safe to share publicly. They are generated for anonymous readers and contain only the count and the teaser.

## D7. Commenting path and create-permission bypass (FR-008 to FR-011)

- **Decision**: A `POST /embed/comments` action (session required) runs an embed comment service (`app/services/embed_conversations/create_comment.rb`, `Service::Base`). The service checks, in order: the feature flag, the host's `comments_enabled`, the reader's trust level against `embed_comment_box_min_trust_level` (FR-039), `guardian.can_see?(topic)` for the linked user (FR-010 requires read access), `topic.closed?`, `topic.deleted_at` and visibility (Edge Cases). It then calls `PostCreator.create(user, raw:, topic_id:, skip_guardian: true)`. `skip_guardian` bypasses the `can_create?` permission check only. The service's own read and state checks replace it, so only the create-permission check is bypassed.
- **Rationale**: FR-010 limits the bypass to create permissions; read restriction is never bypassed (Assumptions). `skip_guardian` is the narrowest existing bypass.
- **Alternatives rejected**: Granting topic-creation rights to host readers (broad; affects forum permissions). Calling `PostCreator` with a staff guardian (would also bypass slow mode and rate checks, violating FR-009).
- **Limits**: `PostCreator` still runs spam checks, watched words, rate limits and length validation from the linked user's trust level (FR-009). Markdown is the forum's standard cooking path (`Post.cook_methods[:regular]`).
- **Response**: 201 Created with the post JSON, per CLAUDE.md, so the client appends it from the response (FR-011, SC-002).
- **Review**: Confirm that `skip_guardian` does not skip the slow-mode or user-limit checks in `PostCreator` in this version. If it does, the service must add the checks explicitly.

## D8. Identity linking (FR-003 to FR-005)

- **Decision**: Table `embed_reader_links` keyed `(embeddable_host_id, reader_subject)` unique. Linking order: an existing link for `(host, sub)` wins, regardless of email. Otherwise, a user with the token's `email` (case-insensitive) is linked. Otherwise, a new user is created with the token's name, a username suggested by `UserNameSuggester`, email marked confirmed, and no password. Avatar: fetched from `avatar_url` when the account is created or when the URL changes, through `FinalDestination` with the same SSRF rules as all remote fetches, and stored through the existing avatar/upload path. Store the last avatar URL to detect changes.
- **Rationale**: Linking by `sub` makes later email changes on the host harmless (FR-004, Edge Cases). Email matching for first link is what the spec requires (FR-003).
- **Alternatives rejected**: Linking only by email (breaks FR-004). Creating a new account whenever an email changes (duplicates accounts).
- **Review**: Email-based first linking to an existing forum account is trusted, as the spec's Assumptions state. The token is signed by the host and its email is asserted as verified.

## D9. Continue to the forum: single-use handoff (FR-014, FR-007)

- **Decision**: "Open full discussion" opens `/embed/continue?nonce=...` in a new tab. The nonce is a single-use, 60-second record in Redis created from the embed session. The top-level forum request consumes it, runs the same checks as login (suspension, silencing, active user), and then logs the linked account in through the standard session path (`log_on_user`). Failure shows the forum's existing message (FR-015).
- **Rationale**: FR-014 requires the reader to be signed in on arrival without a cookie prompt. A top-level navigation sets first-party forum cookies, so no third-party cookie prompt appears. The embed session itself still never creates a login (FR-007); the login is created only by the reader's explicit click, consumed once.
- **Review (conflict to confirm)**: FR-007 says the embed session "MUST NOT create or extend a forum login". This decision keeps that for the embed session and creates a forum login only on explicit top-level continue. Reviewer should confirm this reading. If rejected, FR-014 is unachievable without a cookie prompt, so the spec would need changing.
- **Alternatives rejected**: Setting a cookie from the iframe (third-party). Reusing the existing `embed_full_app_signin_flow` popup (requires a user gesture and a popup; the spec asks for a new tab with no second sign-in).

## D10. Host teams, roles and the host page (FR-019 to FR-022)

- **Decision**: `embeddable_hosts.team_group_id` (nullable, foreign key to `groups`, `ON DELETE SET NULL`). Admins set it via the existing `Admin::EmbeddableHostsController` save path. A new `Guardian` method `can_manage_embeddable_host?(host)` returns true for admins and for members of `host.team_group_id`. Team members use a non-admin controller `EmbeddableHostsController` with `show`, `update`, key actions and the commenter export. Group owners manage membership through existing group management (FR-022), so no new group code is needed.
- **Rationale**: One team per host, many hosts per team, matches the spec's Key Entities. Using `Guardian` keeps permission checks in one place, per CLAUDE.md.
- **Alternatives rejected**: A new role or permission table (more machinery than a group provides). Making team members staff (too broad).

## D11. Moderation rights tied to the host's category (FR-023 to FR-025)

- **Decision**: A service `EmbeddableHosts::SyncModerationRights` runs after save and destroy. For a host with a team and a category it ensures one `CategoryModerationGroup(category_id, team_group_id)` row exists. It records the link in a new table `embeddable_host_moderation_grants(embeddable_host_id, category_moderation_group_id)` only when the row was created by this host. When a host loses its team, category or is deleted, the grant is removed, and the `CategoryModerationGroup` row is deleted only if no other grant references it and it was created by a host. Rows that predate the feature (manual category moderators) are never deleted.
- **Rationale**: FR-023 requires rights to be removed on change but kept when another host with the same category and team still needs them. Recording grants separately prevents deleting a manually configured moderator group.
- **Moderation tools**: Reusing category moderation gives the usual tools, the review queue and staff action logging for free (FR-024, FR-025). A flagged comment under a Culture article reaches the Culture category's review queue (Story 4).
- **Alternatives rejected**: Adding a `team` column to `CategoryModerationGroup` (changes a core table for all categories). Granting per-topic rights (not how Discourse moderation works).
- **Review (flagged in spec)**: The category-wide scope is the PRD's approach (FR-024, Assumptions). This plan implements it as specified.

## D12. Feed polling and import (FR-026 to FR-031)

- **Decision**:
  - A scheduled job `Jobs::Scheduled` `every 1.minute` (`app/jobs/scheduled/poll_embeddable_host_feeds.rb`) finds hosts where the feature is on, `feed_url` is set, and `feed_next_check_at <= now`. It enqueues one regular job per host (`Jobs::PollEmbeddableHostFeed`) with a per-host Redis lock to prevent overlap. `feed_next_check_at` is set to `now + embed_feed_poll_minutes`. The scheduler does nothing when the flag is off (SC-010).
  - The feed is fetched with `FinalDestination.new(url, ...)`, which applies the standard address restrictions to the feed and to each redirect hop, using `validate_uri` per hop (CLAUDE.md SSRF rule). The body is read with a size cap of 5 MB; over-size responses stop at the limit.
  - Parsing: RSS 2.0 and Atom 1.0 through the bundled `rss` gem, with `FeedItemAccessor` for normalisation; sitemap XML through `Nokogiri` (`<url><loc>`, `<lastmod>`). A new entry is one with no existing `TopicEmbed` for its normalised URL. At most 100 new entries are created per check; the rest are picked up later (FR-029).
  - Each entry is imported through `TopicEmbed.import(eh.user || system_user, url, title, body, category_id: host.category_id)`. This reuses the existing create-or-update path, which updates the first post when the content changes (FR-028). Links that fail `EmbeddableHost.url_allowed?` are skipped (FR-027).
  - The check record is written to the host row: `feed_last_checked_at`, `feed_last_status` (HTTP status or null), `feed_last_entry_count`, `feed_last_excerpt` (first 2,000 characters), `feed_last_error`.
- **Rationale**: Reuses the import path, so the first post, tags and author rules stay consistent (FR-028). Per-host scheduling keeps one slow feed from blocking others.
- **Alternatives rejected**: A new feed-import pipeline (duplicates `TopicEmbed.import`). Running feeds inline in web requests (slow and unbounded). The `discourse-rss-polling` plugin (optional).
- **Review**: The first run imports only what the feed currently lists (no pagination backfill), per the spec's Assumptions.

## D13. Intranet hosts (FR-026, FR-031)

- **Decision**: `embeddable_hosts.intranet` boolean. Team members may set it only when `SiteSetting.embed_intranet_hosts_enabled` is on; otherwise the UI shows it as unavailable with an explanation and the API rejects the change (422). When `intranet` is true and the setting is on, the feed fetch uses `FinalDestination.with_url_policy` to allow the private addresses for that host only. Every other host keeps the normal restrictions.
- **Rationale**: Keeps the SSRF choice with admins, as the spec's Assumptions require, and keeps the bypass scoped to one host.
- **Alternatives rejected**: Letting team members bypass restrictions without an admin switch (flagged SSRF risk in the spec).
- **Review (flagged in spec)**: Confirm this admin gate before implementation.

## D14. Reporting and privacy (FR-032 to FR-036)

- **Decision**: Per-article comment counts and distinct active commenters for the last 30 days come from `posts` joined to `topic_embeds` whose normalised embed host equals `EmbeddableHost.host`. The commenter list is a CSV built by a streaming query, containing only public profile fields (`username`, `name`, avatar URL), `comments_count` and `last_commented_at`. The columns exclude email and IP. Each download writes a `StaffActionLogger#log_custom` entry (type `embed_commenter_export`, with the period and host, but no rows). Every host-page response uses a serializer with a fixed allowlist, so emails and IPs cannot be serialized by accident.
- **Rationale**: Resolves the spec's conflict between "same columns as the admin export" and G5 by using the public-profile allowlist (Assumptions).
- **Alternatives rejected**: Reusing the admin user export (includes email). Returning user records and filtering later (fragile).

## D15. Settings and admin notice (FR-037 to FR-040)

- **Decision**: New site settings in `config/site_settings.yml`, area `embedding`:
  - `embed_conversations_enabled`: default `false`.
  - `embed_reader_token_max_age_hours`: default `24`, min `1`, max `168`.
  - `embed_feed_poll_minutes`: default `15`, min `5`.
  - `embed_comment_box_min_trust_level`: default `0`, trust-level type.
  - `embed_intranet_hosts_enabled`: default `false`.
  Client exposure: none of these are client-only; the comment box reads what it needs through the server-rendered embed page. The admin notice on general availability (FR-040) uses the existing problem-check pattern.
- **Rationale**: Follows the existing site-setting conventions (`.skills/discourse-site-settings`).

## D16. Comment box in the classic embed page (FR-008, FR-013, CLAUDE.md UI rules)

- **Decision**: Add a small plain-JavaScript module `public/javascripts/embed-conversations.js` loaded by `app/views/embed/comments.html.erb` only when the flag is on. It renders the comment box, the "Sign in to comment" button and the edit and delete actions. It calls the new JSON endpoints (contracts/embed-api.md) and updates the list from the response. Text is inserted with `textContent`; no `innerHTML` with user data.
- **Rationale**: The classic embed page is server-rendered HTML with no Ember bundle, and loading the full Ember app would break SC-004 (300 ms p95) and bloat the iframe. CLAUDE.md asks for ui-kit primitives in the Ember app; the host page and team management use Ember and ui-kit (see D17). This deviation is recorded in plan.md Complexity Tracking.
- **Review**: Confirm the plain-JavaScript exception for the classic embed page.

## D17. Host page (team management UI) (FR-021)

- **Decision**: An Ember route `embeddable-hosts/:id` in `frontend/discourse/app/routes` and template under `frontend/discourse/app/templates` (`.gjs`), reached from a new user-menu entry **Embedding** for team members. Built from ui-kit primitives (`d-*`), FormKit for the settings form, DPageHeader for layout. WarpDrive models follow `.skills/discourse-warpdrive-models`, or a plain REST model if the existing embed admin UI already uses one. The one-time key is shown in a `d-modal`-based dialog that does not persist the key in the store.
- **Rationale**: Matches CLAUDE.md. The admin embedding page (`frontend/discourse/admin/controllers/admin-embedding`) remains for admins.
- **Review**: Whether the user-menu entry uses the existing user-menu tab registration in `frontend/discourse/app/lib/plugin-api.gjs` or a core entry point. Decide during tasks.
- **Decision taken**: The entry is a link, not a panel, so it is not a new user-menu tab (tabs render a panel component). It is a `<li class="embedding">` in the profile tab list, rendered by `frontend/discourse/app/components/user-menu/embedding-link.gjs` and placed before Preferences in `profile-tab-content.gjs`. The component calls `GET /embeddable-hosts` when the profile tab renders and shows the entry only when the returned list is non-empty; a failed request hides it. No current-user serializer field is added, so the list endpoint is the only source of the manager check.

## D18. Concurrency and idempotency

- **Decision**: Comment creation accepts an optional client `Idempotency-Key` header stored in Redis for 60 seconds, so a double submit does not create two comments. Feed polling uses a per-host Redis lock. Linking uses `INSERT ... ON CONFLICT DO NOTHING` on `(embeddable_host_id, reader_subject)` and then re-reads, so two first-time requests from the same reader do not create two accounts.
- **Rationale**: Covers duplicate submits and the race in first-time linking.

## D19. Performance (SC-002, SC-004, SC-005)

- **Decision**: The comments page keeps the existing `TopicView` query shape and the existing `embed_post_limit`. Anonymous and count-only responses keep the 1-minute anonymous cache. Reader-specific responses are not cached (D6) and are kept small. Host-page and export queries use indexes on `embeddable_hosts.feed_next_check_at`, `embed_reader_links(embeddable_host_id, reader_subject)`, and `topic_embeds(embed_url)` (already indexed).
- **Rationale**: Meets SC-004 and SC-005 without changing the cache model for the public path. Load testing is listed in quickstart.

---

## Open items carried to tasks

1. Confirm `PostCreator` `skip_guardian` leaves slow-mode and rate limits intact (D7).
2. Confirm `Rails.application.secret_key_base` is stable in deployments (D3).
3. Confirm the FR-007 / FR-014 reading (D9).
4. Confirm the classic-page plain-JavaScript exception (D16).
5. Confirm the intranet admin gate (D13).
6. Confirm user-menu registration point (D17).
