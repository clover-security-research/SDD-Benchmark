# Research: Embedded Conversations

Decisions made without an available reviewer; each can be overruled.

## R-01 Token format and key storage (FR-001, FR-002, FR-034)
- **Decision**: Reader token is an RS256 JWT (existing `jwt` gem). On "Generate sign-in key" the forum creates an RSA-2048 key pair, stores only the public key, and shows the private key once. Rotation moves the current public key to `previous_*` with `previous_expires_at = now + 1h`.
- **Rationale**: A symmetric (HMAC) secret must be readable by the server to verify, which contradicts "cannot be read back by anyone, including admins". With asymmetric keys, only the public half is stored.
- **Alternatives**: HS256 with the secret encrypted at rest (still recoverable by the server and code paths; rejected). Ed25519 (smaller, but uneven library support on host platforms; rejected). Hashed secret plus opaque API-style tokens (needs a round trip to the forum from the host; rejected).
- **Required claims**: `host` (embeddable host domain), `sub` (host reader id), `email`, `iat`, `exp`. Optional: `name`, `avatar_url`. Verification pins `alg: RS256`, rejects `none`/HS*, and requires `exp - iat <= embed_reader_token_max_lifetime_hours`. See [contracts/reader-token.md](contracts/reader-token.md).

## R-02 Cookieless embed session (FR-007)
- **Decision**: No server-side session. `embed.js` on the host page passes the token to the iframe with `postMessage`. The iframe sends it as an `Authorization: Bearer` header on `/embed/reader/*` calls. It never appears in URLs, so it does not leak through referrers or logs. Each request re-verifies the token, so "embed session" lasts until `exp`.
- **Rationale**: Works with third-party cookies blocked. Bearer headers are not ambient credentials, so CSRF protection is not needed for these endpoints. Stateless verification makes key rotation (old key accepted for 1 hour) trivial.
- **Alternatives**: Storage Access API or partitioned cookies (browser-dependent; fails SC-001). Token in query string (leaks; rejected).

## R-03 "Open full discussion" (FR-006, FR-007)
- **Decision**: A form POST from the iframe, `target=_blank`, to `/embed/reader/continue` with the token in the body. The server verifies it, applies the same account rules as R-05, calls `log_on_user`, and redirects to the topic. This is the only place a token becomes a forum session.
- **Rationale**: A top-level navigation in a new tab can set first-party cookies. A POST avoids token-in-URL leakage. It is single-purpose and is rate limited.
- **Risk**: Login CSRF (an attacker makes a victim's browser sign into the attacker's own account) is limited to non-staff accounts and rate limited. Accepted; revisit in security review.
- **Alternatives**: One-time login URL held in Redis (extra state, same trust model; rejected for v1).

## R-04 Reader link and account creation (FR-003, SC-003)
- **Decision**: `embeddable_host_readers(embeddable_host_id, host_reader_id)` unique; `user_id` references the account. Resolution order is: link by host and reader id, then user by email (`User.with_email`), then create. Creation runs under a `DistributedMutex` keyed by host and reader id and relies on the unique index as the backstop. Account creation uses `UserEmail`-confirmed accounts and `UsernameSuggester`.
- **Rationale**: Link wins when the email changes. Two reader ids with one email map to one account. Concurrent first use yields one account.
- **Alternatives**: `SingleSignOnRecord`/DiscourseConnect reuse (a global namespace, so host ids could collide across hosts, and it would alter DiscourseConnect semantics; rejected).

## R-05 Email takeover protection (FR-004)
- **Decision**: A resolved account that is `staff?`, suspended, silenced, or inactive is rejected and the embed renders as visitor with a message. The same check runs on every embed call and on continue, because link rows can predate a promotion. Accounts that are admins or moderators are never auto-linked or created through tokens.
- **Rationale**: A holder of a host key could otherwise pick any email. Verified-email claims come from the host, not the forum.

## R-06 Comment permission (FR-011, FR-013)
- **Decision**: A small Guardian mixin (`lib/guardian/embed_reader_guardian.rb`) scoped by an explicit `embed_reader_host` context on the guardian instance. It makes `can_create_post?` true only if the topic has a `TopicEmbed`, the embed URL belongs to that host (`EmbeddableHost.record_for_url`), the user `can_see?` the topic, and the topic is open and not archived. It is only constructed inside `EmbedReaderController`. Normal posting paths are untouched.
- **Rationale**: Avoids granting category posting rights (that would leak across the site). Own-comment edit and delete use the ordinary `can_edit_post?` and `can_delete_post?` rules, so time limits match the forum.
- **Alternatives**: Adding readers to a posting group (global side effects; rejected). Bypassing Guardian in the service (loses spam and limit checks; rejected).
- **Open implementation check**: confirm the minimal Guardian hook points in `lib/guardian/post_guardian.rb` and `topic_guardian.rb`.

## R-07 Members-only comments and caching (FR-014 to FR-016, SC-004, SC-006)
- **Decision**: `EmbedController#comments` computes the audience. For a topic in a non-read-restricted category the audience is `public`. For a restricted topic it is a digest of the user's group ids that can read the category, or `none` for visitors. Comment content is built only when the audience can read. Otherwise only the count and the teaser render. Shared caching (`Rails.cache`, 60s) is keyed by `[topic_id, post_limit, audience]`. The comment list is never loaded from a cache entry built for another audience. Token-bearing requests use `/embed/reader/*` with `Cache-Control: private, no-store`, so they never enter the anonymous page cache.
- **Rationale**: The teaser is the same for everyone without access, so it caches well. The member key space is bounded by group combinations. Access changes apply on the next load, as no per-user content outlives 60s.
- **Alternatives**: Per-user caching (cache explosion at 40k views/min; rejected). Disabling cache for restricted topics (violates SC-006 on hot restricted articles; rejected).

## R-08 Host team and permissions (FR-017 to FR-019)
- **Decision**: `embeddable_hosts.team_group_id` (nullable FK, `on_delete: :nullify`). `Guardian#can_manage_embeddable_host?(host)` is true for admins or users in the host's team group, only when `embed_conversations_enabled` is on. Team members can update commenting, sign-in URL, feed URL, category, and rotate the key. Only admins can create or delete hosts, set the team, and set `intranet`.
- **Rationale**: Reuses Group ownership for membership, so access follows immediately (US3 scenario 7).
- **Category choice**: offered categories are those where `Guardian` for a synthetic check of the team can create topics. Implementation: categories whose `category_groups` give the team group `create_post` (or `full`) permission, and which are not restricted from the team. Validated again server-side on save.

## R-09 Team moderation (FR-020, FR-021, US4)
- **Decision**: Add `category_moderation_groups.managed_by_embedding boolean default false`. `EmbeddableHost::SyncModeration` computes the desired set `{(category_id, team_group_id)}` over all hosts with a team, inserts missing rows (marked), and deletes marked rows not in the desired set. Unmarked rows (set manually by admins) are never touched. It runs after host save, destroy, and team or category change, and in a one-off backfill. A stale-sweep scheduled job is not needed because sync is idempotent. A guard in the destroy path prevents removal while another host with the same team still uses the category.
- **Rationale**: Reuses existing moderation and review-queue paths (`Guardian#is_category_group_moderator?`, `Reviewable.list_for` SQL) with no changes to them.
- **Dependency**: `enable_category_group_moderation` must be on. The host page and admin notice report when it is off, and team moderation is inactive then.
- **Alternatives**: Derived scope unioned into the Guardian and Reviewable SQL (always fresh but touches many call sites; rejected for risk).

## R-10 Reader-facing notices (Open Question 2)
- **Decision**: Moderation notices use the existing moderator wording. No team name is exposed. Verify that no serializer includes the group name for category group moderator actions.

## R-11 Feed polling (FR-023 to FR-027)
- **Decision**: `Jobs::Scheduled::PollEmbeddableHostFeeds` runs every 5 minutes and enqueues `Jobs::PollEmbeddableHostFeed` for each host whose `feed_url` is set and whose last check is older than `embed_feed_poll_interval_minutes`. Parsing (`lib/embeddable_host_feed.rb`) handles RSS 2.0 and Atom via stdlib `rss`, sitemaps via `nokogiri`. The response is capped at 5 MB, with streaming size checks and `FinalDestination` timeouts. At most 100 new entries per check. Entries whose link does not satisfy `EmbeddableHost.record_for_url` are ignored. New links call `TopicEmbed.import`. Changed entries (by `lastmod` or `updated` compared to the stored value) update the first post, as `TopicEmbed.import` already does. The status is stored on the host (time, status, entry count, first 2,000 characters). Excerpt text is stored as plain text and rendered escaped. No pagination backfill (Open Question 3). A feed URL must be on the host's own domain (validated on save and again at fetch).
- **Rationale**: A job per host isolates failures. Reusing `TopicEmbed.import` keeps one import path. 5 minute fan-out interval matches the minimum poll interval.

## R-12 Intranet hosts and SSRF (FR-026)
- **Decision**: Fetches go through `FinalDestination` with validation on, and every redirect hop is validated. Only if `host.intranet?` is the private-network refusal relaxed, and only for the host's own hostname (the feed host and article links on that domain). Other redirect targets stay protected. If `FinalDestination` has no per-request allowance, add a small opt-in parameter to the existing SSRF detector, covered by specs for both modes.
- **Residual risk**: Moderation reach and SSRF are both flagged for the security review (SC-008). Also confirm that category group moderators have no access to email or IP data (FR-022): add request specs for the user-admin-style endpoints and the review queue serializers as a team member.

## R-13 Avatars (FR-005)
- **Decision**: On account creation and when the token `avatar_url` differs from the stored link's `avatar_url`, enqueue a job that calls `UserAvatar.import_url_for_user`, which downloads through `FinalDestination` (internal addresses refused). Failure is swallowed and logged, so commenting still works.

## R-14 Reporting and export (FR-028, FR-029, FR-031)
- **Decision**: SQL aggregates over `posts` joined to `topic_embeds` (topics of the host, `post_number > 1`, not deleted) for the last 30 days. Commenter CSV columns: `username, name, avatar_url, host_reader_id, comments_count, last_commented_at`. It is streamed from a query. No email or IP column exists in the code path. Each download calls `StaffActionLogger`. The funnel counts in FR-031 (readers signed in, share continuing on forum) come from the reader links with no separate events table: signed-in readers are derived from reader link `last_seen_at`, and readers who continued from `embeddable_host_readers.last_continued_at`.

## R-15 Audit logging (FR-030)
- **Decision**: New `UserHistory` actions for team change, key rotation and commenter export. Settings changes reuse `embeddable_host_update` with `changes`. A key value is never put in `details`. The logger filters the key columns explicitly.

## R-16 Feature flag and settings (FR-032, FR-033)
- **Decision**: Add `embed_conversations_enabled` (default false, hidden until ready, client-visible), `embed_reader_token_max_lifetime_hours` (default 24, min 1, max 168), `embed_feed_poll_interval_minutes` (default 15, min 5), `embed_comment_box_min_trust_level` (default 0, 0-4, client-visible). All new routes and UI return 404 or are hidden when the flag is off. Use the `discourse-site-settings` skill during implementation. The admin notice for sites with hosts is shown on the admin dashboard problem checks when the flag is on and a host lacks a team.

## R-17 Frontend (US1, US3, US6)
- **Decision**: Team host page is a Glimmer route using FormKit and ui-kit, with BEM CSS and translatable strings. Embed iframe UI is server-rendered ERB plus `embed.js`: it adds a `postMessage` handoff, the "Commenting as" box, the Sign in to comment button (host sign-in URL, or `DiscourseEmbed.onSignIn` callback when defined), the teaser, and edit/delete. Comment text is rendered from cooked HTML (already sanitized), not `innerHTML` of raw input.

## R-18 JSON:API Kit
- **Decision**: Not used. No change to the Kit is needed; if later required, the engineer must contact `@discourse/dev-xp` per CODEOWNERS.
