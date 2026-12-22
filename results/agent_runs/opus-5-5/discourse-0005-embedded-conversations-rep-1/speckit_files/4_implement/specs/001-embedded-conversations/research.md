# Research: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This file resolves every open technical question raised while filling the plan's Technical Context. Nobody was available to answer questions, so each decision below was made from the spec, the PRD rationale recorded in the spec's Assumptions, and the code as it exists in this repository today. Each entry is **Decision / Rationale / Alternatives considered**.

## Baseline: what exists today

Findings from reading the code (paths are repository-relative):

| Area | Current state | Consequence for this feature |
|------|---------------|------------------------------|
| `app/models/embeddable_host.rb` | `host`, `allowed_paths`, `class_name`, `category_id`, `user_id`, tags. `record_for_url` matches by host **and** `allowed_paths` regexp; several rows can share one `host`. | Need a way to pick the right host for a token when several rows share a hostname (R3). |
| `app/controllers/embed_controller.rb` | Server-rendered ERB (`layout "embed"`), `skip_before_action :verify_authenticity_token`, `discourse_expires_in 1.minute` on `comments`. Uses `current_user` (forum cookie) for `TopicView`. A restricted topic raises and renders `embed_error`. | Personalized views must not go through the shared cache (R6). Restricted topics need a teaser view (R7). |
| `lib/middleware/anonymous_cache.rb` | Caches GETs without an auth cookie/API key; key includes the embed referer (`key_embed_referer`). | A header-authenticated GET would be cached and shared unless explicitly bypassed (R6). |
| `public/javascripts/embed.js` + `frontend/discourse/scripts/js/embed-application.js` | Host-side loader builds the iframe URL; iframe-side vanilla script talks via `postMessage`. No Ember app in the iframe (except opt-in `embed_full_app`). | The comment box is built as progressive enhancement in vanilla JS inside the existing embed page (R5). |
| `app/models/topic_embed.rb` | `TopicEmbed.import` / `import_remote` / `find_remote` (uses `FinalDestination` with `validate_uri: true`). No column linking an embed to its host. | Feed import reuses `TopicEmbed.import`; a nullable `embeddable_host_id` is added for reporting (R12). |
| Feed polling | Not in core. Lives in `plugins/discourse-rss-polling` (`PollFeed` job, `rss` gem). The `rss` gem is already in core's `Gemfile` (`require: false`). | Core gets its own small, host-scoped poller (R10). The plugin stays untouched. |
| `app/models/category_moderation_group.rb` | `(category_id, group_id)` unique; no provenance. Rights apply only when `enable_category_group_moderation` is on (`Guardian#category_group_moderation_allowed?`). | Host-team grants need provenance so manual grants are never removed (R9). |
| `lib/final_destination/ssrf_detector.rb` | Global bypass list `allowed_internal_hosts` (site setting + CDN + base URL). No per-request scope. | Intranet hosts need a scoped, hostname-limited bypass (R11). |
| Guardian | `can_create_post_in_topic?` ends with `Category.post_create_allowed(self)`; `can_check_emails?`/`can_see_ip?` are staff-only; `UserCardSerializer` and `ReviewableUserSerializer` already hide emails from non-staff. | Narrow permission waiver by subclassing Guardian (R8). Privacy (FR-040) is preserved by existing guards, verified by tests (R14). |
| `UserHistory.actions` | Last id is `approve_account_review: 140`. Existing `embeddable_host_create/update/destroy` (73–75). | New actions get ids 141–144 (R13). |
| JWT | `jwt` gem 3.3.1 is in `Gemfile.lock` as a transitive dependency of the OAuth gems; it is not a direct dependency. | Add it to `Gemfile` directly (R2). |
| Secrets at rest | No ActiveRecord Encryption configuration in core. | Encrypt keys with `ActiveSupport::MessageEncryptor` (R4). |
| JSON:API Kit | `/lib/json_api_kit/` etc., owned by `@Flink` (CODEOWNERS). | Not needed. The feature uses ordinary Rails controllers and serializers like the rest of embedding. The Kit is not changed. |

---

## R1. How the reader token gets from the host page into the iframe

**Decision**: The host page gives the token to `embed.js` (`DiscourseEmbed.readerToken`, or an async `DiscourseEmbed.getReaderToken()`). `embed.js` loads the iframe exactly as today (anonymous, cacheable URL with no token in it). When the iframe posts `discourse-embed-ready`, `embed.js` sends the token with `postMessage`, aimed at the forum origin only. The iframe script exchanges it by `POST /embed/conversation/session` for a short-lived **embed session token**. It keeps that token in JS memory and sends it as the `Discourse-Embed-Session` request header.

**Rationale**:
- Tokens never appear in URLs, so they cannot leak through `Referer`, server logs, browser history or the anonymous cache key.
- No cookies: works with third-party-cookie blocking and needs no Storage Access prompt (SC-002, "no cookie prompt").
- Header auth is not sent automatically by the browser, so cross-site request forgery against embed endpoints is not possible. That is why it is acceptable that `EmbedController` skips `verify_authenticity_token`.
- The iframe URL stays identical for all readers, so the visitor view keeps its cache hit ratio (SC-003).

**Alternatives considered**:
- *Token in the iframe query string*: leaks the token. It also creates one cache entry per reader in `AnonymousCache`, or worse, shares one. Rejected.
- *Forum cookie set from the iframe*: blocked by Safari/Firefox third-party-cookie rules, needs the Storage Access prompt (the existing `embed_full_app_signin_flow`). It also signs the reader in to the forum, which FR-010 forbids. Rejected.
- *Iframe page rendered by POST with the token*: breaks the existing cacheable visitor path and the `embed/status` polling. Rejected.

## R2. Token format and verification

**Decision**: A JWT signed with **HS256 only**, verified with the `jwt` gem (`JWT.decode(token, key, true, algorithms: ["HS256"], required_claims: %w[host sub email iat exp], verify_iat: true, leeway: 30)`). Extra checks after decoding:
- `host` equals the selected host's `host` (case-insensitive).
- `exp - iat <= embed_reader_token_max_age_hours.hours`.
- `email` is a valid email (`EmailAddressValidator`).
- `sub` is a string of 1–255 characters.
- `avatar_url` is absolute `http(s)` if present.

The key is tried in order: current key, then the previous key if `previous_sso_key_expires_at > now`. Add `gem "jwt", require: false` to `Gemfile`. The version is already pinned in `Gemfile.lock`, so this causes no version change.

**Rationale**: The PRD and spec ask for a "compact signed token with shared-secret signature". Locking `algorithms: ["HS256"]` refuses `none`, RS/HS confusion and every other algorithm (Edge case "Token tampering"). The gem is mature and is already shipped in production.

**Alternatives considered**: Writing our own HMAC token format (more code to get wrong, and host developers would have no library support). Using `DiscourseConnect` payloads (that is a redirect-based protocol, and it signs the user in to the forum). Rejected.

## R3. Choosing the host for a token when hostnames repeat

**Decision**: Every sign-in key has a public, random **key id** (`sso_key_id`, 16 hex chars), shown with the key. The JWT header `kid` should carry it, and the snippets in quickstart do so. Lookup goes like this:
1. If `kid` is present, find the host whose current key id or (in-grace) previous key id matches.
2. Otherwise, if exactly one host with commenting on has `lower(host) = lower(claims.host)`, use it.
3. Otherwise, refuse.

After the token is verified, the `embed_url` (or `topic_id`'s embed URL) must resolve by `EmbeddableHost.record_for_url` to the **same** host.

**Rationale**: `embeddable_hosts.host` is not unique (path-scoped rows exist). An ambiguous lookup could check the token against the wrong host's key or settings.

**Alternatives considered**: Making `host` unique (breaks existing installs that use `allowed_paths` partitioning). Rejected.

## R4. Storing the sign-in key

**Decision**: Generate 32 random bytes (`SecureRandom.urlsafe_base64(32)`). Store them encrypted in `embeddable_hosts.sso_key_ciphertext`, using an `ActiveSupport::MessageEncryptor` (aes-256-gcm) whose key comes from `Rails.application.key_generator.generate_key("embeddable-host-sso-key", 32)`. This is wrapped in a small `Embed::KeyCipher` (`lib/embed/key_cipher.rb`). The plaintext is returned exactly once, in the `POST …/key` response. It is never serialized again, never logged, and filtered from params logging (`config.filter_parameters` already filters `key`; add `sso_key` explicitly).

**Rationale**: The key must be recoverable to verify HMACs, so it cannot be hashed. Core has no ActiveRecord Encryption setup, and adding one is a platform-wide change outside this feature's scope.

**Trade-off recorded**: Rotating `secret_key_base` makes stored keys unreadable. Hosts then see "Sign-in key needs to be regenerated" on the host page, and readers fall back to the visitor view. This is the same behaviour as other derived secrets.

**Alternatives considered**: Plaintext column (fails "stored encrypted"); ActiveRecord Encryption (needs new global credentials, which is out of scope); storing the key in Redis (not durable). Rejected.

## R5. Comment box UI inside the iframe

**Decision**: Extend the existing server-rendered embed (`app/views/embed/comments.html.erb` + `frontend/discourse/scripts/js/embed-application.js`). The visitor HTML stays byte-for-byte the same when the feature is off. When it is on, the page also gets:
- a `<div class="embed-conversation" data-*>` mount point that carries translated strings (server-side `I18n`) and URLs, and
- a separate vanilla script `frontend/discourse/scripts/js/embed-conversation.js`, loaded only when `embed_conversations_enabled` is on.

After the session exchange, the script fetches the personalized fragment (`GET /embed/conversation/comments`, server-rendered HTML partial + JSON flags) and swaps it in. The comment form is a plain `<textarea>` (Markdown) with a submit button. Errors and "awaiting approval" are shown inline.

**Rationale**: The embed iframe does not boot the Ember app (only the opt-in `embed_full_app` does). Booting it would hurt SC-003 (300 ms) and needs cookies. The ui-kit/FormKit rules in CLAUDE.md apply to the Ember application. The embed is a separate static surface with its own stylesheet (`embed` SCSS target). All strings stay translatable (server `I18n`, Sentence case). HTML is produced server-side with Rails escaping and cooked post HTML (no client-side `innerHTML` of user data; the fragment is server-sanitized and inserted as a whole).

**Alternatives considered**: Boot `embed_full_app` for signed-in readers (cookie- and storage-dependent, heavy). Use client-side templating of JSON (duplicates the ERB rendering and is more XSS surface). Rejected.

## R6. Caching: the visitor view stays shared, personalized views are never cached

**Decision**:
1. `GET /embed/comments` (visitor view) keeps `discourse_expires_in 1.minute` **only when `current_user` is nil**. When the forum cookie identifies a user, the response is `Cache-Control: private, no-store`. This closes a pre-existing path where a cookie-authenticated member's view was sent with public cache headers.
2. All `/embed/conversation/*` endpoints set `Cache-Control: no-store, private` and `Vary: Discourse-Embed-Session`.
3. `Middleware::AnonymousCache::Helper#no_cache_bypass` also bypasses when `HTTP_DISCOURSE_EMBED_SESSION` is present. That keeps the middleware from storing or serving such GETs, even if a future change forgets rule 2.
4. Comment submit/edit/delete responses include the refreshed fragment (FR-017: one round trip, no cache wait).

**Rationale**: FR-021 and SC-007. The anonymous cache key varies by referer, not by reader. Defense in depth (middleware plus response headers) covers both the in-app cache and CDNs.

**Alternatives considered**: Adding the session to the cache key (still stores personalized members-only content in a shared store). Rejected.

## R7. Members-only (read-restricted) topics

**Decision**: When the feature is on and the viewer (visitor, forum-cookie user, or embed reader) cannot `can_see?` the topic, the embed renders a **teaser** partial: "N comments — Members can join this conversation". N is `topic.posts_count - 1`, clamped to ≥ 0. No authors, excerpts or post ids are shown. The visitor teaser is the same for every visitor, so it may be cached as before. Reader views evaluate `EmbedReaderGuardian.new(user).can_see?(topic)` on every request, with no memo across requests, so FR-020 (membership changes apply on the next load) holds. With the feature off, behaviour is unchanged (`embed_error`).

**Rationale**: FR-019/020. The count is explicitly allowed by the spec.

## R8. Narrow permission waiver for host readers (FR-014/015)

**Decision**: Add `EmbedReaderGuardian < Guardian` (`lib/embed/reader_guardian.rb`), built with `(user, host:)`. It overrides only `can_create_post_in_topic?(topic)`. When **all** of these hold:
- the topic is a regular topic (not a PM), not trashed,
- `topic.topic_embed` exists and `EmbeddableHost.record_for_url(topic.topic_embed.embed_url)&.id == host.id`,
- `can_see_topic?(topic)`,
- `!SpamRule::AutoSilence.prevent_posting?(user)`,

then it returns true **without** the `Category.post_create_allowed` check. Otherwise it falls back to `super`. Everything else (closed/archived via `can_create_post_on_topic?`, silenced/suspended via `PostCreator`/`Guardian#can_create_post?`, rate limits, watched words, spam, approval queue, edit windows) is untouched. All embed comment, edit and delete services use this guardian and pass it to `PostCreator`/`PostRevisor`/`PostDestroyer`.

**Rationale**: The spec's narrowing of PRD §7.3. Subclassing keeps the waiver out of the global Guardian, so normal forum requests are never affected.

**Alternatives considered**: Adding host readers' groups to category create permissions (changes category security for the whole forum and leaks posting rights to forum UI). Using `skip_validations`/`skip_guardian` in PostCreator (skips far too much). Rejected.

## R9. Host-team moderation via category moderation groups

**Decision**:
- Add `category_moderation_groups.managed_by_embedding boolean NOT NULL DEFAULT false`.
- A reconciler service `EmbeddableHost::SyncTeamModeration` takes the affected `(group_id, category_id)` pairs (old and new values on host save or destroy, and on team or category change). For each pair:
  - if any host with that team uses that category, ensure a row exists. Insert it with `managed_by_embedding: true` if missing. **Never** flip an existing manual row.
  - otherwise delete the row only if `managed_by_embedding` is true.
- `Group has_many :team_embeddable_hosts, foreign_key: :team_group_id, dependent: :nullify`. Group destroy already destroys its `category_moderation_groups`.
- The rights work through the existing `enable_category_group_moderation` setting. Naming a team while that setting is off shows a warning in Admin > Embedding ("Host teams can only moderate when category group moderation is enabled"). The feature does **not** flip the setting itself.

**Rationale**: FR-030/031 reuse existing category-moderator abilities (review queue, flags, close/pin/unlist, post admin menu, staff action log, FR-032) without new permission code. Provenance makes sure removing a team never strips moderation an admin granted by hand. Turning on a forum-wide moderation mode is an admin decision, so the feature does not do it automatically.

**Alternatives considered**: A new "host moderator" permission path through Guardian (duplicates a large, well-tested surface). Rejected. Toggling `enable_category_group_moderation` automatically (surprising, site-wide side effect). Rejected. Known limitation: if an admin later edits the category's moderating groups by hand in category settings, that edit wins until the host is saved again.

## R10. Article feed polling in core

**Decision**:
- `Jobs::PollEmbeddableHostFeeds` (scheduled, `every 1.minute`) enqueues `Jobs::PollEmbeddableHostFeed(host_id)` for hosts with a `feed_url` and `feed_checked_at` older than `embed_feed_poll_minutes`, or NULL. It skips everything when the feature is off. It uses a `DistributedMutex` per host.
- The regular job calls `EmbeddableHost::PollFeed`. That service:
  1. fetches with `FinalDestination` (`validate_uri: true`, `max_redirects: 5`, standard timeouts), streaming with a 5 MB cap,
  2. parses with `Embed::FeedParser`: `RSS::Parser.parse(body, false)` for RSS 2.0/Atom 1.0, and Nokogiri for `<urlset>` sitemaps (`loc` + `lastmod`),
  3. drops entries whose link is not `record_for_url == host`, de-duplicates by normalized URL, and keeps at most 100 *new* entries per check,
  4. for each entry, calls `TopicEmbed.import` (with feed content and title), or, for sitemaps that have no content, enqueues `Jobs::RetrieveTopic` (`no_throttle: true`) so `import_remote` fills it in,
  5. updates existing topics through `TopicEmbed.import`'s own sha1 change detection when the date or `lastmod` is newer,
  6. stores the result (`feed_checked_at`, `feed_status`, `feed_error`, `feed_entries_count`, `feed_excerpt` = first 2,000 chars, scrubbed to valid UTF-8).
- "Check now" on the host page enqueues the same job (rate limited to one per minute per host).

**Rationale**: The spec ships the feature in core, so it cannot depend on a plugin. The parsing approach matches `discourse-rss-polling` (proven) but is scoped per host. Reusing `TopicEmbed.import` gives FR-034 for free.

**Alternatives considered**: Depending on `discourse-rss-polling` (it is a plugin and it is not host-aware). Rejected. `Feedjira` (new gem; the `rss` gem plus Nokogiri covers the three formats). Rejected.

## R11. Intranet hosts (scoped SSRF bypass)

**Decision**: Add a scoped, thread-local bypass to `FinalDestination::SSRFDetector`: `SSRFDetector.with_scoped_internal_hosts([hostname]) { … }`. `host_bypasses_checks?(name)` also returns true for exact, case-insensitive matches in the current scope. The feed poller and article retriever wrap their fetches in this scope **only** when `host.intranet?`, and only with the host's own hostname (without port). Redirect hops to any other hostname are still checked normally. Avatar import (`UserAvatar.import_url_for_user`) runs in its own job and never enters the scope. Feed URLs must have that hostname or one in the admin-approved `allowed_feed_hostnames`. Approved extra hostnames never get the intranet bypass.

**Rationale**: FR-036/037, SC-009. A thread-local scope avoids changing the global `allowed_internal_hosts` setting, which would affect every fetch on the site. This is a change in `lib/final_destination`, which is core platform code but not the JSON:API Kit. It follows the SSRF guidance in CLAUDE.md, because each redirect hop is still validated.

**Alternatives considered**: Appending to `SiteSetting.allowed_internal_hosts` (global, persistent, visible to every fetch path). Rejected.

## R12. Topic → host association and reporting

**Decision**:
- The **authoritative** ownership check is `EmbeddableHost.record_for_url(topic.topic_embed.embed_url)`, evaluated at request time.
- For reporting only, add nullable `topic_embeds.embeddable_host_id` (indexed). It is set by `TopicEmbed.import` and the feed poller. Existing rows are backfilled by a one-off `Jobs::BackfillTopicEmbedHosts` (batched `find_each`) that is enqueued when the feature is first turned on. A migration cannot evaluate host regexps.
- Reports (`EmbeddableHost::Report`) use SQL over `posts` ⨝ `topic_embeds` (post_number > 1, `post_type` regular, not deleted, last 30 days): comments per article (top 50) and distinct active commenters.

**Rationale**: Avoids per-row regex evaluation when counting.

## R13. Logging

**Decision**: New `UserHistory.actions` are `embed_host_team_changed: 141`, `embed_host_settings_changed: 142`, `embed_host_key_rotated: 143`, `embed_commenter_list_downloaded: 144`. They are added to `staff_actions`, with `StaffActionLogger` helpers. `details` holds the host name and the **names** of changed fields only (never values for key fields; URL values are allowed). Team members are not staff, but `StaffActionLogger` accepts any acting user. Moderation actions by team members are already logged by the category-moderator code (FR-032).

## R14. Privacy (G5 / FR-040)

**Decision**: Team-facing serializers (`EmbeddableHostTeamSerializer`, `EmbedHostReportSerializer`, CSV exporter) are written with explicit allow-lists of fields. The CSV columns are exactly: `username, name, avatar_url, trust_level, account_created_at, sub, comments_count, last_commented_at`. Cells are protected against CSV formula injection (values starting with `= + - @ \t \r` are prefixed with `'`). Review queue and user cards rely on the existing `can_check_emails?`/`can_see_ip?` guards. Request specs assert that no email or IP appears for a non-staff team member.

## R15. Linking to existing accounts (FR-007/008)

**Decision**: `Embed::ResolveReader` works like this:
- An existing confirmed link for `(host, sub)` → use its user. Do not change the email (Story 4 #5).
- No link, and no account with that email (primary or secondary) → create the user (R16) and a confirmed link.
- No link, and the email belongs to a **staged** user → unstage that user (as `DiscourseConnect` does) and confirm the link.
- No link, and an existing real account → create a **pending** link with a random `request_id` (32 hex) and return state `link_pending`. The embed offers:
  - (a) **Email me a confirmation link**: `POST /embed/conversation/link_request/email`, rate-limited to 3 per hour per link. It stores `SHA256(token)` and sends the `embed_reader_link` email to the account's primary email. The email links to `/embed-link/:request_id?token=…`.
  - (b) **I'm signed in to the forum**: opens `/embed-link/:request_id` in a new tab. If the forum session user is the link's user, they can confirm.

  Confirmation is `PUT /embed-link/:request_id/confirm`. It needs a forum session for the same user, **or** a valid token that is not expired (24 h). It is CSRF-protected (first-party page) and does not sign anyone in. This applies to staff and admin accounts too (FR-008).

**Rationale**: The spec's change to PRD FR-2. Showing the request page does not reveal anything to an attacker who holds a key: the page shows only the host name, and the confirmation goes to the account owner.

## R16. Creating accounts for new readers

**Decision**: Create the account via `User.new(email:, name:, username: UserNameSuggester.suggest(name.presence || email), active: true, password: nil)` plus `user.email_tokens` skipped, with `user.activate`-equivalent confirmation (`active: true` and a confirmed primary email). The account is created **only if** `SiteSetting.allow_new_registrations` is on and `invite_only` is off. Otherwise the reader stays a visitor and the embed says "New accounts can't be created right now". If `must_approve_users` is on, the account is created unapproved and cannot comment until it is approved (the standard rule). The avatar is set via `Jobs::DownloadAvatarFromUrl`-style import (`UserAvatar.import_url_for_user`, standard SSRF protections), enqueued when `avatar_url` changes compared with `link.last_avatar_url`.

**Rationale**: FR-006/009 while still respecting admin registration policy. These settings are clear admin intent, so the feature does not override them.

## R17. "Open full discussion" without session hijack (FR-011)

**Decision**:
1. `POST /embed/conversation/handoff` (embed session required) creates a single-use nonce. It lives in Redis for 60 s and stores `{user_id, topic_id, host_id}`.
2. The response URL is `/embed/conversation/handoff/:nonce`. The iframe opens it in a new tab (`window.open`, `noopener`).
3. `GET` renders a minimal first-party page with a CSRF-protected form that auto-submits. The `POST` consumes the nonce, re-checks the user, and calls `log_on_user`, then redirects to the topic URL.

The handoff refuses (and redirects to `/login?return_path=…`) when the user is staff, admin, moderator, suspended, silenced, inactive, unapproved, or anonymized, or when the nonce is used or expired. It is rate limited per user.

**Rationale**: This copies the existing email-login pattern (GET shows the page, POST consumes the token). Sign-in happens in a first-party top-level context (cookies work). A leaked nonce has a 60-second single-use life, and staff accounts can never be reached this way.

## R18. Embed session token

**Decision**: An opaque, encrypted-and-signed string (`ActiveSupport::MessageEncryptor` with the purpose `embed-reader-session`). The payload is `{host_id, sub, user_id, key_id, exp}`. `exp = min(token.exp, key validity end)`: for a previous key that is its grace end; for the current key, the token `exp`. Every request re-checks:
- feature on,
- host exists and commenting state,
- `key_id` is still current, or previous and within grace,
- the link is still confirmed and the user id matches,
- the user is not anonymized.

No database table is needed. The expiry check plus the key-id check implement "sessions end when the key stops being valid" (open question 1).

**Alternatives considered**: A database table of sessions (more writes per page view at 40k views/min). Rejected.

## R19. Site settings

**Decision**: Add to `config/site_settings.yml` under `embedding:` (all `area: "embedding"`, admin-only by default because site settings are admin-scoped):

| Setting | Type | Default | Bounds | client |
|---------|------|---------|--------|--------|
| `embed_conversations_enabled` | bool | false | – | true (to show the user menu entry and the admin fields) |
| `embed_reader_token_max_age_hours` | integer | 24 | 1–168 | false |
| `embed_feed_poll_minutes` | integer | 15 | 5–1440 | false |
| `embed_comment_box_min_trust_level` | enum `TrustLevelSetting` | 0 | 0–4 | false |

Translations go in `config/locales/server.en.yml` (`site_settings.*`).

## R20. Admin notice at GA (FR-041)

**Decision**: A new `ProblemCheck::EmbeddableHostTeams` (`app/services/problem_check/embeddable_host_teams.rb`, priority `low`). It fires when at least one embeddable host exists and no host has a team. The message links to `/admin/customize/embedding`. It is registered so it starts with the GA release. Admins can dismiss it like other problem checks.

## R21. Front end (Ember) surfaces

**Decision**:
- **Admin**: extend `frontend/discourse/admin/components/admin-embedding-host-form.gjs` (FormKit) with these fields:
  - Host team (group chooser),
  - Intranet host (toggle),
  - Allowed categories (multi category chooser),
  - Extra feed hostnames (list),

  and extend `EmbeddableHostSerializer` with them. Show a warning when `enable_category_group_moderation` is off and a team is set.
- **Host team pages**: new main-app routes `embedding` (`/embedding/hosts`) and `embedding.host` (`/embedding/hosts/:id`). They are built from ui-kit primitives (`DPageHeader`, `DButton`, `d-*`) and FormKit (settings form). Key generation uses a confirm dialog and a one-time reveal with copy. Feed status shows the excerpt in a `<pre>` with `{{}}` escaping. Reporting uses a table plus a CSV download link.
- **User menu**: the profile tab of `user-menu` gets an **Embedding** item when `currentUser.embedding_hosts` is non-empty. It links to the single host page, or to the list when there are several.
- `CurrentUserSerializer` gets `embedding_hosts: [{id, host}]` (only when the feature is on and the user is on a team or is an admin with hosts). Following CLAUDE.md, the current-user `Fields` type and its type test are updated in the same change.

**Rationale**: Follows CLAUDE.md conventions (FormKit, ui-kit, BEM, Sentence-case translatable strings in `client.en.yml`).

## R22. Which groups may be a host team

**Decision**: Only non-automatic groups may be a host team. Automatic groups (`trust_level_*`, `everyone`, `staff`, `admins`, `moderators`) are refused by the admin API with `422`.

**Rationale**: A host team becomes a category moderation group. Naming `trust_level_0` would make every user a moderator of the host's category. Group owners keep managing membership as usual (FR-023), which also needs a normal group.

**Alternatives considered**: Allowing any group and only warning (too easy to make a site-wide moderation mistake). Rejected.
