# Phase 0 Research: Embedded Conversations

No `NEEDS CLARIFICATION` remain. Each item: Decision, Rationale, Alternatives.

## R1. Token format and verification
- **Decision**: JWT, HS256, signed with the host's sign-in key. Required claims: `host` (the `EmbeddableHost` id as string), `sub` (reader id), `email`, `iat`, `exp`; optional `name`, `avatar_url`. Verify with `algorithms: ["HS256"]` pinned (reject `none`/others), zero leeway beyond 60 s clock skew on `iat`, `exp - iat <= embed_reader_token_max_age_hours`. Optional `kid` header selects current vs previous key; without it, try current then previous (only while previous is within grace). The host claim is compared with the host resolved from the page referer/`embed_url` **and** the article's host.
- **Rationale**: Standard, libraries exist in Node/PHP/Python (FR-038). Pinning the algorithm blocks algorithm-confusion.
- **Dependency finding (T001)**: `jwt` 3.3.1 is already bundled, but only as a transitive dependency of the OmniAuth gems (and `lib/auth/google_oauth2_authenticator.rb` already calls `::JWT`). It was not a direct dependency, so `gem "jwt"` was added to the `Gemfile` and `jwt` to the `DEPENDENCIES` list of `Gemfile.lock` (same locked version, no new gem).
- **Alternatives**: DiscourseConnect-style HMAC query payloads (not self-describing, no expiry semantics); asymmetric keys (better secrecy but the spec defines a single shared "sign-in key" shown once).

## R2. Storing a key that "cannot be read back"
- **Decision**: HS256 needs the secret, so it cannot be hashed. Store it in `embeddable_host_keys.encrypted_secret`, encrypted with `ActiveSupport::MessageEncryptor` (AES-256-GCM, key derived from `Rails.application.secret_key_base` with a dedicated salt). Never in serializers, logs (add to filtered params), or the staff action log. Plain value returned only in the generate/rotate response. Rows have `status` (`current`/`previous`) and `retire_at`; a scheduled sweep (and verification-time check) retires previous keys after 1 hour.
- **Alternatives**: plaintext column (violates FR-022); storing only a hash and verifying a derived signature (impossible with HS256).

## R3. Embed identity without cookies or a forum login
- **Decision**: No forum session and no cookie. The host page hands the reader token to the embed iframe by `postMessage`; `embed.js` sends it in the `X-Embed-Reader-Token` header (never in a URL). The server verifies it (R1), links the account (R4), and returns an **embed session credential**: an opaque value signed with the server secret (not the host key) holding user id, host id and the original token `exp`, sent back as `X-Embed-Reader-Session`. Subsequent embed requests may present either; the credential never outlives the token's `exp`, so rotating or retiring a key does not end established readers (Q1) while new sessions require a token signed by a currently valid key. `current_user` is never set; only actions calling `require_embed_reader!` accept the identity (FR-008), and it is accepted only when the request's referer host matches the host (edge case: wrong domain).
- **Open full discussion** always requires a currently valid reader token, not the credential (FR-009, R11).
- **Alternatives**: first-party cookie (blocked in cross-site iframes in Safari/Firefox, violates SC-001); stateless re-verification of the token only (would end sessions one hour after rotation, contradicting Q1).

## R4. Account linking and takeover guards
- **Decision**: `EmbedReaders::Linker` in one transaction with an advisory lock on (host, reader id): existing `embed_reader_links` row, else `User.find_by_email` (via `UserEmail`), else create via `UserCreator`-compatible path (`User.new` + `active: true`, email token confirmed, lowest trust level, `UserNameSuggester.suggest(name)`), honouring `EmailValidator` allow/block lists. Refuse and treat as visitor when the matched user is staff, suspended or not active (FR-004). If a different reader id on the same host presents an email already linked to another reader, reuse the user without relinking (one identity, SC-009) unless the user is staff. Deleted users: stale link is removed and re-linking proceeds. Invite-only/approval requirements are bypassed explicitly (spec assumption).
- **Alternatives**: `UserAssociatedAccount` with provider "embed": rejected, it is tied to authenticators and shown in profile security UI; a dedicated unique-indexed table is simpler and invisible to users.

## R5. Host-team moderation scoped to host articles
- **Decision**: Do **not** use `category_moderation_groups` (category-wide). Add `EmbedHostGuardian` (mixed into `Guardian`) with `is_host_team_moderator_for_topic?(topic)`: true when `embed_conversations_enabled`, topic's `topic_embed.embeddable_host.team_group_id` is among the user's group ids. Wire it into `can_perform_action_available_to_group_moderators?`, `can_review_topic?`, `can_moderate_topic?`, post-level hide/delete/see-flags predicates already keyed off category group moderation, and into `Reviewable.viewable_by`/`can_see_review_queue?` via an added OR-clause joining `reviewables.topic_id → topic_embeds → embeddable_hosts.team_group_id`. `topic_embeds.embeddable_host_id` is set at import and backfilled lazily (resolve via `EmbeddableHost.record_for_url` on first need and persist). Rights follow the host automatically when its category changes, it loses the team, or it is deleted (FK nullified/`dependent` handling), so FR-027 needs no sync job. Group membership is read live (FR-020/US3-9).
- **Rationale**: Meets FR-026 without limiting category choice; no stale rows.
- **Alternatives**: auto-managing `category_moderation_groups` (leaks to every other topic in the category, forbidden by FR-026); restricting category choice (the spec's fallback, rejected as unnecessary).
- **Privacy**: serializers used on host-team surfaces omit email/IP; reviewable/flag serializers already hide them from non-staff.

## R6. Caching and restricted comments
- **Decision**: Reader-specific responses (any with a reader token or session header) and any response for a read-restricted topic send `Cache-Control: private, no-store` and `Vary: X-Embed-Reader-Token, X-Embed-Reader-Session`. Public-category, token-less requests keep `discourse_expires_in 1.minute`. Since a restricted article served to a visitor contains only the count and teaser, it's also uncacheable by CDN to avoid mixed views: the decision is made server-side per request before any cache header is chosen. Group changes take effect at next load because the category visibility check runs every time (FR-017).
- **Alternatives**: `Vary` only (CDN support uneven); caching teaser-only pages (risk of serving the wrong audience on misconfigured caches).

## R7. Posting comments
- **Decision**: `POST /embed/comments` calls `NewPostManager` as the linked user with `topic_id`, `skip_guardian: true` for the create-post permission only; our own checks run first (host match, host commenting on, topic open/visible/restricted-category read access, not silenced/suspended, min trust level). Rate limits, spam, watched words, length limits and queued-post behaviour then apply exactly as for forum posts. Edit/delete use the normal `PostRevisor`/`PostDestroyer` with a guardian for the linked user (so the forum's edit window applies; FR-015). The response includes the re-rendered comment list for that reader (FR-014).
- **Alternatives**: a bespoke `Post.create`: bypasses spam checks.

## R8. Feed polling
- **Decision**: Core scheduled job `PollEmbeddableHostFeeds` every 5 minutes enqueues `PollEmbeddableHostFeed` for hosts whose `feed_url` is set, enabled and due per `embed_feed_poll_minutes`. `EmbedFeed::Fetcher` uses `FinalDestination` (5 MB cap via streaming, per-hop SSRF validation); `EmbedFeed::Parser` handles RSS 2.0, Atom 1.0 and sitemap (`lastmod`) with Nokogiri; entries whose link doesn't pass `EmbeddableHost.record_for_url` for this host are skipped; at most 100 new entries per run; new ones through `TopicEmbed.import_remote`/`import`, changed (by `lastmod`/`updated`/content sha) updated as today. Result row stores time, HTTP status, entry count and first 2,000 chars. Feed URL host must equal the host's domain (validated on save and at fetch).
- **Alternatives**: extending `discourse-rss-polling` (plugin, tag/category-oriented, no host scoping, no sitemap, not always installed).

## R9. Intranet host SSRF exception
- **Decision**: Add `FinalDestination::SSRFDetector.with_allowed_hosts(hostnames) { ... }` (thread-local, block-scoped) consulted by `host_bypasses_checks?`. `EmbedFeed` and `TopicEmbed.import_remote` wrap their fetches in it for hosts with `intranet: true`, passing only the host's own exact hostname (no wildcards, no subdomains). Redirects, entries and images to other hostnames get no allowance. Image downloads happen in `PullHotlinkedImages`; the job resolves the post's topic embed host and applies the same block. Only admins may change `intranet` (service policy `admin_only_intranet_change`).
- **Alternatives**: global `allowed_internal_hosts` site setting (site-wide, not per host, admin-only but too broad).

## R10. Avatars
- **Decision**: Enqueue `FetchEmbedReaderAvatar` (never inline) which uses `UserAvatar#import_url_for_user` (existing `FinalDestination`-protected path), only when account was created via the host, or the token's avatar URL changed and the user has not uploaded a custom avatar (`user.uploaded_avatar_id` nil / system). Failures are swallowed.

## R11. Open full discussion
- **Decision**: `POST /embed/handoff` (requires valid current reader token) rejects staff, suspended, inactive and second-factor accounts, else stores a single-use 60-second random code in Redis and returns the URL `/embed/continue/<code>`. The embed opens it in a new tab; `EmbedContinueController#show` consumes the code, `log_on_user`, redirects to the topic. Visitor fallback: URL straight to the topic.
- **Alternatives**: DiscourseConnect login (requires SSO site settings, global effect).

## R12. Rate limiting
- **Decision**: `RateLimiter` keyed per IP and per host for invalid token attempts (e.g. 20/min) and per user for comment submissions on top of the standard post limits; valid token verification isn't throttled by invalid-attempt counters from other sources.

## R13. UI placement
- **Decision**: User menu "Embedding" entry (shown from a flag in the current-user serializer: `embeddable_hosts` the user's teams run, empty for others), host page as a new Ember route `/embedding/hosts/:id` backed by `EmbeddingHostsController`. Admin host form gets a group picker (excluding automatic and self-join groups, validated server-side) and the Intranet toggle. Reporting numbers come from queries, with the dashboard counts computed on demand and cached for a few minutes. "Readers signed in" and "continued on forum" counts are recorded with lightweight `EmbedReaderLink#last_seen_at` and a `handoff_count`/event counter (see data model).

## R14. Staff action log
- **Decision**: New `UserHistory` action types for host team change, key rotation/retire, host settings change (changed field names only) and commenter list download, with `details` that never include secrets.

## R15. Documentation (FR-038)
- **Decision**: A developer-guide page with Node, PHP and Python token samples under `docs/developer-guides/docs/`, plus site setting descriptions in `config/locales/server.en.yml`. Admin notice at GA through the existing admin notices service (`app/services/admin_notices`), shown when hosts exist and none has a team.
