# Research: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question for the plan. Each entry records the decision, why it was chosen, and what else was considered. Nobody was available for clarification, so every choice below was made from the spec, the decisions table D1–D7, and the existing code. Where a choice goes beyond the spec, it is marked **(planning decision)**.

## Survey of existing code this feature builds on

| Area | Existing code | How the feature uses it |
|---|---|---|
| Hosts | `app/models/embeddable_host.rb` (`host`, `allowed_paths`, `class_name`, `category_id`, `user_id`, tags; `record_for_url`, `url_allowed?`) | Extended with team, key, commenting, URLs, intranet and feed-status columns |
| Admin host CRUD | `app/controllers/admin/embeddable_hosts_controller.rb`, `EmbeddableHostSerializer`, `frontend/discourse/admin/components/admin-embedding-host-form.gjs`, `StaffActionLogger#log_embeddable_host` | Admin-only fields added to the same form and controller |
| Embed rendering | `app/controllers/embed_controller.rb` (`comments`, `status`, `count`, `info`), `app/views/embed/*.html.erb`, `app/views/layouts/embed.html.erb`, `frontend/discourse/scripts/js/embed-application.js` (iframe), `public/javascripts/embed.js` (host page) | Visitor view stays here. Reader endpoints are added alongside |
| Shared cache | `lib/middleware/anonymous_cache.rb` (GET, no auth cookie, keyed on URL + hashed referer for `/embed/`; stored only when the action calls `discourse_expires_in`) | Visitor view keeps it. Reader requests bypass it |
| Article import | `TopicEmbed.import`, `TopicEmbed.import_remote`, `TopicEmbed.find_remote` (`FinalDestination` + `FinalDestination::HTTP`), `TopicRetriever`, `Jobs::RetrieveTopic` | Reused by the feed poller. Host-specific fetch policy threaded through |
| Outbound fetch protection | `lib/final_destination/ssrf_detector.rb` (`PRIVATE_IP_RANGES`, `blocked_ip_blocks`, `lookup_and_filter_ips`), `lib/final_destination/http.rb` | Gains an opt-in per-call list of extra allowed private ranges, with a fixed never-allowed list |
| Category moderation | `CategoryModerationGroup`, `Guardian#is_category_group_moderator?`, `Reviewable` visibility via `category_moderation_groups`, setting `enable_category_group_moderation` | Host team grants are rows in this table, marked as host-managed |
| Posting | `PostCreator` (`guardian:` option, `skip_guardian`), `Guardian#can_create_post_in_topic?` (category `post_create_allowed`), `PostRevisor`, `PostDestroyer` | A reader guardian subclass waives only the category post-create check |
| One-time codes | `EmailLoginCode` (6 digits, HMAC-hashed, 10 min, 5 attempts, `purpose` enum), `Jobs::SendEmailLoginCode` | New purpose for confirming account ownership |
| Login | `CurrentUser#log_on_user`, `UserAuthToken` | Used only by the first-party continue handoff |
| Staff log | `UserHistory.actions` (last id 140), `StaffActionLogger` | New actions for team, key, settings, downloads and staff-link refusals |
| CSV | `Jobs::ExportCsvFile`, `UserExport` | Not reused for the commenter list (see R-14) |
| Avatars | `UserAvatar.import_url_for_user` (uses `FinalDestination`) | Reader avatars for accounts this feature created |
| Usernames | `UserNameSuggester.suggest` | Username for new reader accounts |
| Admin notices | `ProblemCheck` subclasses in `app/services/problem_check/` | Rollout notice and moderation-setting warning |
| Feed parsing | `rss` gem in core `Gemfile` (`require: false`), Nokogiri | RSS/Atom via `RSS::Parser`; sitemaps via Nokogiri |
| JWT | `jwt` 3.3.1 in `Gemfile.lock` | Reader token verification (ES256) |

The existing feed-polling plugin is not reused or referenced from core. Core must not depend on a plugin, and its per-feed model differs from per-host polling.

---

## R-1 Reader token format and sign-in key type

- **Decision**: A reader token is a compact **JWT signed with ES256** (ECDSA P-256 / SHA-256). The host's "sign-in key" that the host team generates is the **private key** (PKCS#8 PEM). It is generated on the server, shown once and never stored. The forum stores only the matching **public key** PEM and a key id (`kid`). Verification uses `JWT.decode` with `algorithms: ["ES256"]` pinned and the public key(s) of the host named in the `host` claim. **(planning decision)**
- **Rationale**: FR-028 needs a random secret that is shown once and "stored so it can't be read back from the forum's data or interfaces". A symmetric HS256 secret has to be stored in usable form to verify signatures, so a database or backup leak would let anyone mint tokens. With an asymmetric key, the forum never holds anything that can sign. ES256 is supported by `jwt` 3.3.1 without extra gems. It is also standard in the libraries the docs will show (Node `jose`/`jsonwebtoken`, PHP `firebase/php-jwt`, Python `PyJWT[crypto]`).
- **Alternatives considered**:
  - HS256 with the secret encrypted at rest: still readable by anyone with the DB and `secret_key_base`. Fails FR-028.
  - HS256 with the stored secret derived from `secret_key_base` + a per-host salt: same problem.
  - EdDSA: `jwt` 3.x needs the separate `jwt-eddsa` gem, and there is less host-side library support.
  - Host uploads its own public key: more setup friction (SC-005) and harder for non-technical teams. It could be added later as an alternative to "Generate".

## R-2 Token claims and validation rules

- **Decision**: Required claims: `host` (string, equals a configured `EmbeddableHost#host`), `sub` (string ≤ 255), `email` (verified email), `iat`, `exp`. Optional: `name` (≤ 255), `avatar_url` (absolute http/https ≤ 1000), `kid`. Validation order:
  1. Parse the header and payload without trusting them, look up the host by `host`, and fail closed if the host is missing or has commenting configuration but no key.
  2. Verify the signature with the host's current public key. If that fails and the previous key has not expired (`previous_key_expires_at > now`), try the previous key.
  3. Check that `exp > now`, `iat <= now + 60s` (clock skew), and `exp - iat <= embed_reader_token_max_age_hours`.
  4. Check that `host` matches the host that `EmbeddableHost.record_for_url(embed_url)` resolves for the article in this request.

  Any failure results in a visitor and is never an error page. Failures are counted under a rate-limited log key with no token contents.
- **Rationale**: Implements FR-003 and the replay, long-lived and `host` mismatch edge cases. Pinning the algorithm blocks `alg` confusion (`none`, HS256 with the public key used as a secret).
- **Alternatives considered**: A `jti` replay cache. Not needed: the token only starts a short embed session (it never becomes a forum session), and `exp` is bounded. It would add Redis writes on a hot path.

## R-3 How the token reaches the forum, and the embed session

- **Decision**:
  - The host page passes the token to `embed.js` as `DiscourseEmbed.readerToken` (string) or `DiscourseEmbed.getReaderToken` (function returning a string or a Promise).
  - `embed.js` never puts the token in the iframe URL. When the iframe posts `{type: "discourse-embed-ready"}`, `embed.js` sends `{type: "discourse-reader-token", token}` with `postMessage`, using the forum origin as `targetOrigin`.
  - `embed-application.js` accepts the message only from the expected parent origin (the `data-referer` origin, which the server already provides). It then `POST`s to `/embed/reader/session`.
  - The server returns an **embed session token**: an `ActiveSupport::MessageVerifier`-signed, purpose-scoped payload `{host_id, link_id | pending_user_id, user_id, gen, exp}`, with `exp = min(token.exp, now + max_age)`. The iframe keeps it in memory only and sends it as the `Discourse-Embed-Reader` request header to the `/embed/reader/*` endpoints.
  - "End all reader sessions" increments `embeddable_hosts.reader_session_generation`. Sessions carrying an older `gen` are rejected.
  - **(planning decision)**: stateless signed session plus a per-host generation counter, rather than a sessions table.
- **Rationale**:
  - Keeping the token out of URLs means it never lands in logs, the referer or the anonymous cache key (FR-021). It also keeps the visitor GET identical for everyone.
  - The session is a header, not a cookie, so it works when third-party cookies are blocked and needs no storage-access prompt (SC-002). It cannot be sent by another site (no CSRF). It is only read by `EmbedReaderController` and is never accepted by `Auth::DefaultCurrentUserProvider`, so it cannot act as a forum session (FR-009).
  - A generation counter gives O(1) revocation for a whole host (Edge case "key rotation"). Each request reloads the user and link, so suspensions, deleted links and staff promotions apply at once.
- **Alternatives considered**:
  - Token in the iframe `src` query: leaks into logs and Referer headers, and splits the anonymous cache per token.
  - First-party cookie set inside the iframe: blocked by the target browsers (D7).
  - `embed_reader_sessions` table: needs cleanup jobs and a write per load. Not needed for the stated revocation needs.
  - Storage Access API: the problem the PRD is trying to remove (71% dismissal).

## R-4 Account resolution and linking (D1)

- **Decision**: `EmbedConversations::ResolveReader` (a `Service::Base`) runs these steps in order:
  1. Find `EmbedReaderLink` by `(embeddable_host_id, sub)`. If found and its user is usable, it wins (the edge case "same sub, different email later").
  2. Otherwise find a user by the token email (`UserEmail`, case-insensitive, primary or secondary).
     - Staff user (admin or moderator): refuse, log `embed_reader_staff_refused`, and return state `staff_refused`.
     - Non-staff user: return state `link_required` with `pending_user_id`. No posting is allowed until the user confirms (R-5).
     - Exception (Edge case "two hosts, same email"): if that user already has an `EmbedReaderLink` with `origin: created` on another host whose `team_group_id` equals this host's non-null `team_group_id`, create the link straight away with `origin: same_team`.
  3. Otherwise create the user.
     - Fields: `email` (treated as confirmed: `active: true`, email token confirmed), `name`, and a username from `UserNameSuggester.suggest(name.presence || email)`.
     - Global sign-up rules still apply: `allow_new_registrations`, `invite_only`, email allow and block lists, `ScreenedEmail`, `must_approve_users` (the account is created unapproved, and the comment box explains it is awaiting approval).
     - Create the link with `origin: created`. If an email-based race creates a duplicate, re-run step 2.

  Staged users with the same email are not taken over. The account is treated as existing and gets `link_required`; confirming by code unstages it through the normal path. Links whose user is deleted, anonymised or staged are removed by `after_destroy`/anonymiser hooks and lazily on lookup.
- **Rationale**: FR-004–FR-006, SC-008 and SC-009. Respecting site sign-up rules is the "safe reading" consistent with D2: a host decides who its readers are, but the forum's rules still apply. **(planning decision)** for `must_approve_users`/`invite_only`.
- **Alternatives considered**: PRD email-match auto-linking. Rejected by D1.

## R-5 Ownership confirmation for existing accounts

- **Decision**: Two paths. Both end by creating `EmbedReaderLink(origin: confirmed)` and returning a fresh session token.
  1. **One-time code**: `POST /embed/reader/link/code` creates `EmailLoginCode` with new purpose `embed_reader_link`, keyed by the *account's* email (not the token email if they differ by case). It is sent with a new email template. `POST /embed/reader/link/verify` checks the code (existing 5-attempt and 10-minute rules) and that the session's `pending_user_id` still matches.
  2. **First-party sign-in**: `POST /embed/reader/link/request` stores a single-use Redis grant `{host_id, sub, pending_user_id}` (10 min) and returns `/embed/connect/:grant`. The iframe opens it with `window.open`. That first-party page needs a forum login (normal login flow, any method including 2FA and social) and then shows "Connect this account to readers on {host}?". On POST (CSRF-protected), it checks that `current_user.id == pending_user_id` and that the user is not staff, then creates the link. The iframe polls `GET /embed/reader/session/status` (with `Discourse-Embed-Reader`) until the link exists, then upgrades its session.

  Rate limits: code sends 3 per 10 min per pending user and 10 per hour per IP; verify uses the `EmailLoginCode` attempt limit.
- **Rationale**: FR-005 names both methods. Reusing `EmailLoginCode` gets HMAC-hashed codes, attempt limits and the cleanup job for free.
- **Alternatives considered**: An emailed magic link. It would need a first-party click anyway and is weaker against mail-scanner prefetch.

## R-6 "Open full discussion" handoff (D7)

- **Decision**:
  - `POST /embed/reader/handoff {topic_id}` is available only for linked, active, unsuspended, non-staff readers on a topic that is an article of the host and that they can see. It stores `embed_handoff:<sha256(token)> → {user_id, topic_id}` in Redis with `ex: 120` and returns `{url: "/embed/continue/<token>"}`. The iframe opens the URL in a new tab.
  - `GET /embed/continue/:token` reads the grant without consuming it and renders a minimal first-party page. If the browser is already signed in as that user, it redirects straight to the topic and consumes the grant. Otherwise it shows a single "Continue as @username" button. The `POST` (CSRF token, `GETDEL`, single use) re-checks the user's status, calls `log_on_user`, and redirects to `topic.relative_url`.
  - **(planning decision)**: one confirmation click.
- **Rationale**: FR-008 asks for a grant that is single-use, lasts ≤ 2 minutes and is bound to one topic. The confirm click stops login CSRF: a host team member could otherwise send a forum user a handoff URL for an account the team controls and silently sign them in as it. Using `GETDEL` makes redemption atomic, so a second use always fails. Mail and link scanners that prefetch the GET cannot use up the grant.
- **Alternatives considered**: Logging in on GET (login CSRF, prefetch consumption). Logging in inside the iframe (D7).

## R-7 Reader guardian and the permission waiver (D2)

- **Decision**: `EmbedConversations::ReaderGuardian < Guardian`, built with `(user, host:)`. It overrides only the private `can_create_post_in_topic?`. If `topic` is an article of `host` (R-8), it runs the parent method's other checks (system-message replies, `SpamRule::AutoSilence`) but replaces `Category.post_create_allowed(self)` with `true`. For any other topic it defers to `super`. Every other rule is still enforced by the base `Guardian`, `PostCreator` and the controller: `can_see_topic?`, closed and archived (`can_create_post_on_topic?`), trashed, silenced (`PostCreator`/`can_create_post?` path), suspended (`PostCreator#valid?`), slow mode, rate limits, watched words, Akismet-style spam hooks, `NewPostManager` approval queues and post length.

  The controller also refuses unlisted topics (`topic.visible == false`), topics of other hosts, commenting off, and trust level below `embed_comment_box_min_trust_level` before calling `NewPostManager`.
- **Rationale**: FR-012–FR-015 and D2. Subclassing keeps the waiver contained to a guardian built only in the reader controller. The global `Guardian` gains no new branch.
- **Alternatives considered**:
  - `skip_guardian: true` on `PostCreator`: skips everything (the D2 problem).
  - Adding host-reader logic to core `Guardian`: puts the risk on every request path.

## R-8 Identifying "articles of a host"

- **Decision**: Add a nullable `topic_embeds.embeddable_host_id` (FK, indexed). It is set by `TopicEmbed.import` when the host is known (feed, retrieve, and `record_for_url(embed_url)` at import time). `TopicEmbed#host_article_of?(host)` checks the column. If the column is null (legacy rows), it falls back to `EmbeddableHost.record_for_url(embed_url)&.id == host.id` and lazily backfills. A one-off `Jobs::BackfillTopicEmbedHosts`, enqueued by a post-deploy migration, fills existing rows in batches.
- **Rationale**: Reporting (FR-037/FR-040) needs set-based queries per host. The fallback keeps correctness before the backfill finishes. The edge case "host deleted" keeps topics: the FK is `on_delete: :nullify`.
- **Alternatives considered**: Matching regexes on every request (slow for reports). A join table (unnecessary, since an embed URL belongs to at most one host).

## R-9 Caching (D3)

- **Decision**:
  - `GET /embed/comments` stays the visitor view and still calls `discourse_expires_in 1.minute`. It ignores any reader material.
  - For a read-restricted article, it now renders the **members teaser** (count only) instead of `embed_error` when `embed_conversations_enabled` is on. The teaser contains nothing personal, so it is safe to share-cache.
  - Identified readers load `GET /embed/reader/comments` with the `Discourse-Embed-Reader` header. That action never calls `discourse_expires_in` and sets `Cache-Control: private, no-store`.
  - `Middleware::AnonymousCache::Helper#no_cache_bypass` also returns false when `HTTP_DISCOURSE_EMBED_READER` is present (defence in depth: such a request can never be *served from* the shared cache either).
- **Rationale**: FR-019–FR-022 and SC-003. Visitors are the high-volume traffic, and their path is unchanged. Group membership is evaluated per request, so FR-022 holds.
- **Alternatives considered**: Varying the cache on the reader (the PRD §7.2 / D3 problem). Edge-side includes (no infrastructure for it).

## R-10 Comment UI inside the embed

- **Decision**: Keep the embed as server-rendered ERB plus the small vanilla `embed-application.js`. The Ember app is not loaded.
  - Extract `app/views/embed/_comments.html.erb` (list and header) and add `_reader_box.html.erb` (status line "Commenting as @x", textarea, submit, errors), `_members_teaser.html.erb` and `_sign_in.html.erb`.
  - Reader endpoints that change comments return `{html, message?}`. `html` is the re-rendered comments fragment, so FR-016 needs one round trip.
  - Edit and delete controls appear only on the reader's own posts where `ReaderGuardian#can_edit?`/`can_delete?` allow it. Editing uses an inline textarea with the raw text fetched from `GET /embed/reader/comments/:id/raw`.
  - All strings come from `config/locales/server.en.yml` under `embed.reader.*`, rendered into the fragment or `data-*` attributes (FR-042).
- **Rationale**: The embed must stay light (SC-003) and works today without Ember. `embed_full_app` is a separate, existing mode and is not changed.
- **Alternatives considered**: Building the reader UI on `embed_full_app`. That loads the whole app in the iframe, relies on cookies (third-party blocked) and is much heavier.

## R-11 Sign-in button

- **Decision**: For visitors on a host with commenting on and `sign_in_url` set or a callback present, the fragment shows **Sign in to comment**. On click, the iframe posts `{type: "discourse-reader-sign-in"}` to the parent. `embed.js` calls `DiscourseEmbed.onSignIn()` if it is defined, otherwise it navigates `window.top` to `sign_in_url` with `return_to=<article URL>` appended. Navigation happens in `embed.js` on the host page, so no `allow-top-navigation` sandbox issues arise. After the host signs the reader in, the host page reloads or calls `DiscourseEmbed.setReaderToken(token)`, which re-sends the token message.
- **Rationale**: FR-010.

## R-12 Host teams, host page, access control

- **Decision**:
  - `embeddable_hosts.team_group_id` (nullable FK to `groups`, `on_delete: :nullify` handled in a `Group` `before_destroy` that also runs the moderation sync).
  - New `EmbeddableHostGuardian` methods mixed into `Guardian`: `can_manage_embeddable_host?(host)` returns `is_admin? || (SiteSetting.embed_conversations_enabled && host.team_group_id && user.group_ids.include?(host.team_group_id))`. Group membership is checked on every request, so removed members are refused at once (Story 4.7).
  - Non-staff UI lives in the main app at `/embedding/hosts/:id` (Ember route, `frontend/discourse/app/routes/embedding-host.js`), backed by `EmbeddingHostsController` (non-admin, `requires_login`). Requests for hosts the user cannot manage return 404 (`Discourse::NotFound`), so nothing about the host is revealed (Story 4.6).
  - The user menu profile tab lists **Embedding** links built from `current_user.embeddable_hosts_managed` (`CurrentUserSerializer`, `include_*?` only when the setting is on and the list is non-empty). The `CurrentUser` `Fields` interface and type test are updated in the same change, per CLAUDE.md.
- **Rationale**: FR-023–FR-025. A main-app route avoids the admin constraint (`AdminConstraint`), which non-staff can't pass.
- **Alternatives considered**: Opening `/admin/customize/embedding` to non-staff (would mix admin-only and team fields and route constraints). A plugin (spec says core).

## R-13 Host moderation grants (D6)

- **Decision**:
  - Add `category_moderation_groups.embeddable_host_managed boolean NOT NULL DEFAULT false`.
  - `EmbedConversations::SyncHostModeration.call(group_ids:, category_ids:)` runs after every change of team, category, approval or host deletion. It runs in the same transaction and recomputes the desired set `{(category_id, team_group_id)}` over all hosts with a team. It inserts missing pairs with `embeddable_host_managed: true` (`insert_all`, `unique_by` index, so an existing hand-made row is kept and left unmarked). It deletes rows that are `embeddable_host_managed` and no longer desired. Hand-made rows are never touched (FR-032).
  - Approved categories: join table `embeddable_host_approved_categories`, managed only by admins. The team can set `category_id` only to an approved id. The admin can set any category, and doing so does not add it to the approved list.
  - Warning (FR-027): `EmbeddableHost#category_has_foreign_topics?(category_id)` is an `exists?` over topics in the category that are not `TopicEmbed` rows of this host (excluding the category definition topic). It is returned as `warnings: ["category_has_other_topics"]` in the admin save/preview response and shown in the admin form before confirmation.
  - **Dependency on `enable_category_group_moderation`** **(planning decision)**: guardian-based moderation already requires this site setting. Host grants are written whatever its value, but they only take effect while it is on. The admin host form and a `ProblemCheck::EmbedHostTeamsNeedCategoryModeration` notice warn when any host has a team and the setting is off. Changing the global setting silently was rejected.
- **Rationale**: Reusing `CategoryModerationGroup` gives the review queue, flags, topic and post admin tools and staff-log entries at once (FR-031). Staff action logs already record category-moderator actions.
- **Alternatives considered**:
  - A separate host-moderation permission path: duplicates guardian logic and is error-prone.
  - `source_embeddable_host_id` on the row: breaks for several hosts sharing one team and category (the unique `(category_id, group_id)` index allows one row only).

## R-14 Commenter list CSV (D5)

- **Decision**: Synchronous streamed CSV from `GET /embedding/hosts/:id/commenters.csv?from=&to=`. The period is capped at 366 days and the response is limited by the host's comment volume. Rows come from one aggregate SQL query: posts by users with an `EmbedReaderLink` for this host, on topics whose `topic_embeds.embeddable_host_id = host.id`, `post_number > 1`, not deleted, regular post type, grouped by user.

  Columns are exactly `user_id, username, name, reader_id, trust_level, created_at, comments_count, last_commented_at` (FR-040). The column list is a frozen constant shared by the CSV and a spec that asserts no other columns. Each download logs `embed_commenter_list_downloaded` with `{from, to, rows}`. Values are escaped against formula injection by prefixing `'` to cells starting with `= + - @`.
- **Rationale**: The data is small (one host's commenters). The admin export job carries user_list columns with private data and an upload/notification flow that is wrong for non-staff.
- **Alternatives considered**: Adding a `Jobs::ExportCsvFile` entity. Heavier, and it risks reusing the private-column user export (D5).

## R-15 Feed polling

- **Decision**:
  - `Jobs::EmbedFeedsScheduler` (scheduled, `every 1.minute`) enqueues `Jobs::PollEmbedHostFeed(host_id)` for hosts with a `feed_url` and `feed_last_checked_at` older than `embed_feed_poll_minutes`, only while the master setting is on. A per-host Redis `SET NX EX` lock prevents overlap.
  - Fetch with `FinalDestination` (validate each hop, max 5 redirects, same-host check on the final URI) and `FinalDestination::HTTP` with `open_timeout 10s`, `total_timeout 30s`, and a streaming read that stops at 5 MB.
  - Detection:
    - Root `<rss>`/`<feed>`: `RSS::Parser.parse(body, false)`.
    - Root `<urlset>`: Nokogiri over `<url><loc>` + `<lastmod>`.
    - `<sitemapindex>`: rejected as unsupported in v1, which also follows the no-backfill rule.
  - Entries whose link fails `host.url_matches?(link)` (host match + `allowed_paths`) are skipped. New entries are sorted newest first (`pubDate`/`updated`/`lastmod`) and capped at 100 per check.
    - RSS/Atom with content: `TopicEmbed.import(author, link, title, content, category_id: host.category_id, embeddable_host: host)`.
    - Sitemap entries: `TopicEmbed.import_remote(link, embeddable_host: host)`, which fetches the article with the host's fetch policy.
    - Changed entries: RSS/Atom content changes are handled by the existing `content_sha1` comparison. For sitemaps, `lastmod > topic_embed.updated_at` triggers `import_remote`.
  - Result written to the host: `feed_last_checked_at`, `feed_last_status` (HTTP code), `feed_last_error` (error class key, translatable), `feed_last_entry_count`, `feed_last_excerpt` (first 2,000 chars, scrubbed to valid UTF-8). Rendered escaped in the UI.
- **Rationale**: FR-033/FR-034, SC-006. Reusing `TopicEmbed.import*` gives "update the first post as the existing import does".
- **Alternatives considered**: Reusing the feed-polling plugin's services (plugin dependency from core is not allowed). `Feedjira` (new gem; `rss` is already present).

## R-16 Intranet hosts and SSRF (D4)

- **Decision**:
  - Admin-only `embeddable_hosts.intranet boolean` and `intranet_allowed_ranges text` (newline-separated CIDRs). Validation: each entry must parse as `IPAddr`, must lie entirely inside `SSRFDetector::PRIVATE_IP_RANGES`, and must not overlap `NEVER_ALLOWED_RANGES`.
  - `FinalDestination::SSRFDetector` gains `NEVER_ALLOWED_RANGES` = loopback `127.0.0.0/8`, `::1/128`, link-local `169.254.0.0/16`, `fe80::/10`, `0.0.0.0/8`, `::/128`, and cloud metadata addresses (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`). These are always refused whatever is allowed.
  - `ip_allowed?(ip, extra_allowed: [])` allows an IP in `PRIVATE_IP_RANGES` only if it is inside one of `extra_allowed` and not in `NEVER_ALLOWED_RANGES` or `blocked_ip_blocks`.
  - The option is threaded through `lookup_and_filter_ips`, `FinalDestination.new(url, allowed_private_ranges:)` (used for resolve and hop validation) and a `FinalDestination::HTTP#allowed_private_ranges=` accessor.
  - Only `EmbeddableHost#fetch_options` passes it, and only when `intranet?` is true. Avatar fetching (FR-007) never passes it.
  - `feed_url` must be http/https and its hostname must equal the host's hostname (port allowed only if it equals the host's configured port). It is checked at save and again on each redirect hop (final URI host must still match).
- **Rationale**: FR-035/FR-036 and D4. It is opt-in per call, so every existing caller keeps today's behaviour.
- **Alternatives considered**: Adding hosts to `allowed_internal_hosts` (site-wide bypass of *all* IP checks, including metadata). Rejected.

## R-17 Key rotation

- **Decision**: `POST /embedding/hosts/:id/key`.
  - First generation: creates a keypair and stores `reader_public_key`, `reader_key_id`, `reader_key_created_at`.
  - Rotation: moves the current key to `previous_reader_public_key`, `previous_reader_key_id`, `previous_reader_key_expires_at = now + 1h`, then stores the new one.
  - The response is the one and only place the private key PEM appears. It is never logged. Rails parameter filtering is updated for `private_key`, and the controller marks the response `Cache-Control: no-store`.
  - Log `embed_host_key_rotated` with `{kid, rotated: bool}`.
  - Sessions already issued keep running to their `exp` (Assumption OQ1). "End all reader sessions" (`POST /embedding/hosts/:id/end-sessions`) bumps the generation and is logged as `embed_host_reader_sessions_ended`.
- **Rationale**: FR-028, edge case "key rotation".

## R-18 Settings, feature flag and admin notice

- **Decision**: New settings in the `embedding:` group of `config/site_settings.yml`, all with `area: "embedding"`:
  - `embed_conversations_enabled` (bool, default false, `client: true`)
  - `embed_reader_token_max_age_hours` (int, default 24, min 1, max 168)
  - `embed_feed_poll_minutes` (int, default 15, min 5)
  - `embed_comment_box_min_trust_level` (enum `TrustLevelSetting`, default 0)

  Every new route checks the master setting with a `before_action` (`raise Discourse::NotFound`). The scheduler is a no-op while it is off. Admin-only fields are hidden from the host form while it is off. `ProblemCheck::EmbedHostTeamsAvailable` (an informational notice) shows when the setting is on, at least one host exists and no host has a team (FR-041). It links to the admin embedding page.
- **Rationale**: FR-001, FR-002, FR-041. The `discourse-site-settings` skill conventions apply. The upcoming-changes framework was considered and not used, because the spec names a plain admin setting.

## R-19 Staff action log

- **Decision**: Append to `UserHistory.actions`:
  - `embed_host_team_changed: 141`
  - `embed_host_key_rotated: 142`
  - `embed_host_settings_changed: 143`
  - `embed_commenter_list_downloaded: 144`
  - `embed_reader_staff_refused: 145`
  - `embed_host_reader_sessions_ended: 146`

  Add them to `staff_actions` so they appear in the staff log filter. Add `StaffActionLogger` methods. Field changes store *names only* in `details` (FR-029): `changed: sign_in_url, commenting_enabled`. `embed_reader_staff_refused` is logged with `acting_user: Discourse.system_user`, `target_user: <staff user>` and `context: host`.
- **Rationale**: FR-023, FR-028, FR-029, FR-006. Category-moderator actions already go to the staff log (FR-031).

## R-20 Reporting on the host page

- **Decision**: `EmbedConversations::HostActivity` runs two queries per request, limited to the last 30 days:
  - Comments per article: top 50 topics by comment count, with title and URL.
  - Active commenters: distinct `user_id` over reader-link users.

  Both join `topic_embeds.embeddable_host_id`. Index used: `posts(topic_id, created_at)` exists. The result is cached for 5 minutes per host in `Discourse.cache`.
- **Rationale**: FR-037. Small data volume per host.

## R-21 Testing approach

- **Decision**:
  - RSpec request specs for every endpoint, including negative auth and privacy cases.
  - Model and service specs for linking, the guardian waiver, moderation sync, SSRF ranges, the feed parser and the CSV columns.
  - System specs with page objects for the host page, the admin host form and the embed reader flow. The embed is driven by a fixture host page served by a test route, so the real iframe and postMessage path runs.
  - QUnit rendering tests for the new Ember components.

  The `discourse-writing-rspec-tests` and `discourse-writing-js-tests` skills apply.
- **Rationale**: SC-007 and SC-009 require automated proof. Security-sensitive negatives (staff refusal, members-only leak, cache bypass, CSV columns, intranet metadata refusal) are first-class tests.

## R-22 JSON:API Kit

- **Decision**: Not used. The new endpoints follow the existing embedding controllers, which use ActiveModel serializers and `render_serialized`. No change to `lib/json_api_kit/` or other Kit-owned paths is needed, so no Kit-owner approval is required.
