# Phase 0 Research: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided from the
spec, the repository's agent guide (`CLAUDE.md`) and the existing code. Decisions that the PM,
eng lead or embedding maintainer should confirm are collected in
[Decisions to confirm](#decisions-to-confirm) at the end.

## What exists today (findings)

| Area | Where | Relevant behaviour |
|---|---|---|
| Embed page | `app/controllers/embed_controller.rb`, `app/views/embed/comments.html.erb`, `app/views/layouts/embed.html.erb` | Server-rendered iframe page. Uses `current_user` (forum cookie) for `TopicView`; calls `discourse_expires_in 1.minute`, which only caches for anonymous requests. A topic the guardian cannot see raises and renders an error. |
| Shared copy | `lib/middleware/anonymous_cache.rb` | Redis cache keyed by full request URI, `Accept`, host and (for `/embed/`) the referer hash. Only filled when a controller calls `discourse_expires_in`; only consulted for GETs without an auth cookie. |
| Host script | `public/javascripts/embed.js`, `frontend/discourse/scripts/js/embed-application.js` | Vanilla JS, no Ember. Parent builds the iframe URL from `window.DiscourseEmbed`; iframe posts `discourse-resize`/`discourse-scroll` to the referer (or `*` with `embed_any_origin`). Parent's origin check is a substring match. |
| Hosts | `app/models/embeddable_host.rb`, `app/controllers/admin/embeddable_hosts_controller.rb` | `host`, `allowed_paths` (regexp), `category_id`, `user_id`, tags. Several rows may share one `host` with different `allowed_paths`. `record_for_url` resolves a URL to a row. Admin-only CRUD, logged with `StaffActionLogger#log_embeddable_host`. |
| Articles | `app/models/topic_embed.rb`, `lib/topic_retriever.rb`, `lib/post_creator.rb` | `TopicEmbed.import` / `import_remote` create the topic. `topic_embeds` has no reference to the host. `PostsController` permits `embed_url` for **any API request**, so a `topic_embeds` row alone does not prove the topic was created by the embed import. |
| Outbound fetches | `lib/final_destination.rb`, `lib/final_destination/http.rb`, `lib/final_destination/ssrf_detector.rb` | IPs are filtered at connect time. `allowed_internal_hosts` bypasses **all** filtering for a hostname, including loopback and link-local. No per-request, narrower exception exists. |
| Group moderation | `lib/guardian.rb`, `lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb`, `app/models/reviewable.rb`, `app/models/concerns/roleable.rb` | Scoped by category (`is_category_group_moderator?(category)`, `category_moderation_groups`). The review queue filters with an `EXISTS` on `category_moderation_groups`. |
| Feeds | `plugins/discourse-rss-polling` | Plugin only; core cannot depend on it. Its fetch code (`FinalDestination#get`, `rss` gem) is a usable pattern. `rss` and `nokogiri` are core gems. |
| Tokens | `Gemfile.lock` | `jwt` 3.x is already loaded and used by core (`lib/auth/google_oauth2_authenticator.rb`). |
| Automatic groups | `app/models/user.rb#set_automatic_groups` | Requires `active`, not staged and `email_confirmed?`. |
| Framework ownership | `CODEOWNERS` (JSON:API Kit section) | `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/api_changes/` are owned and must not be changed without the owner's approval. |

## Decisions

### R1 — Sign-in key is an asymmetric key pair; tokens are ES256 JWTs

- **Decision**: "Generate sign-in key" creates an ECDSA P-256 key pair on the server. The
  private key (PEM) is returned once in the response and never stored; only the public key is
  stored. Reader tokens are compact JWTs accepted with exactly one algorithm, `ES256`, pinned in
  the verifier (`JWT.decode(token, key, true, algorithm: "ES256")`).
- **Rationale**: FR-040 requires that the key cannot be read back by anyone, including admins.
  A shared HMAC secret has to be stored in a recoverable form to verify signatures, so anyone
  with database, backup or console access could mint tokens for every linked reader. With a
  public key at rest, a database leak discloses nothing that can sign. Pinning one algorithm
  satisfies "signed in the one supported way" (FR-006) and rules out `none`/algorithm-confusion.
  ES256 is supported by the common Node, PHP and Python JWT libraries and by `jwt` + OpenSSL
  here without a new gem.
- **Alternatives considered**: HS256 with the secret stored encrypted (still readable by the
  application and operators; fails FR-040). HS256 with only a hash stored (cannot verify HMAC).
  EdDSA (needs an extra gem with `jwt` 3.x and has weaker PHP support). Host-generated keys with
  public-key upload (better still, but a second setup step and against "generate a key" in
  Story 4; can be added later without changing verification).

### R2 — The verifying key is chosen by the article, never by the token

- **Decision**: The server resolves the article's `EmbeddableHost` from the `embed_url`
  (`EmbeddableHost.record_for_url`) or, for an existing topic, from
  `topic_embeds.embeddable_host_id`. The token is verified with **that** record's current key,
  then its previous key if `previous_reader_key_expires_at` is in the future. The `host` claim
  must equal that record's `host` (case-insensitive). No key lookup is ever driven by a claim or
  a client-supplied host id.
- **Rationale**: FR-006 (the host the token names is the host of the article) and FR-007. Also
  several host rows can share a hostname, so a claim cannot identify a row.
- **Checks, in order, all required**: feature on; host has a key; signature (ES256); `exp` in
  the future; `iat` not in the future (60 s leeway); `exp − iat ≤
  embed_reader_token_max_age_hours`; `host`, `sub`, `email`, `iat`, `exp` present and
  well-typed; `sub` ≤ 255 chars; `email` syntactically valid; `host` matches. Any failure yields
  the same "no reader" outcome with no detail to the client.

### R3 — Token transport: `postMessage` then POST body; never a URL

- **Decision**: The host page sets `DiscourseEmbed.readerToken` (or calls
  `DiscourseEmbed.setReaderToken(token)`). `embed.js` does not add it to the iframe URL. The
  iframe announces `discourse-embed-ready`; the parent answers with `discourse-reader-token`
  using the forum's exact origin as `targetOrigin`. The iframe POSTs the token in a JSON body to
  `POST /embed/reader/session`. `reader_token`, `handover_code` and `private_key` are added to
  `config/initializers/filter_parameter_logging.rb`.
- **Rationale**: FR-009 (not in addresses or logs), FR-022.
- **Alternatives considered**: Query parameter (logged, cached, leaks via referer). Cookie
  (third-party cookies are blocked or prompt; breaks SC-001).

### R4 — Reader session: opaque, in-memory, embed-only

- **Decision**: A successful exchange returns a 32-byte random session token. The server stores
  only its SHA-256 in Redis (`embed_reader_session:<digest>`) with the host id, link id, user id
  and the host's `reader_session_generation`, with a TTL equal to the reader token's remaining
  life. The iframe keeps the token in a JavaScript variable only (no cookie, no web storage) and
  sends it in a `Discourse-Embed-Session` request header to `/embed/reader/*` endpoints.
- The session is read only by `Embed::ReaderController` via a small `EmbedReader::Session`
  class. It is **not** wired into `Auth::DefaultCurrentUserProvider`, so `current_user` stays
  nil and no other controller, MessageBus channel or API path accepts it (FR-008).
- Every request re-checks: feature on, host exists, generation matches, link is `active`, the
  account is in good standing. Revocation increments `reader_session_generation`, which ends all
  of the host's sessions at once without scanning Redis (FR-042).
- **Rationale**: A header-borne bearer token is not ambient, so the endpoints are not exposed
  to CSRF even though `EmbedController` skips CSRF verification. Redis with TTL avoids one
  database write per signed-in page view. Nothing is keyed by guessable values (FR-007,
  Assumption 9).
- **Alternatives considered**: Forum session cookie (signs the reader in to the forum;
  violates FR-008). Database table (write per page view). Stateless signed session (cannot be
  ended individually; still needs the generation check).

### R5 — Reader links, account creation and owner confirmation

- **Decision**: New table `embed_reader_links`, unique on `(embeddable_host_id,
  external_reader_id)`. Resolution for a valid token:
  1. Link exists → use its `user_id` regardless of the token's email (FR-016). The account's
     email is never updated.
  2. No link, no account with that email (primary or secondary) → create an account
     (`UserNameSuggester` from the name; never from the email local part, to avoid publishing
     it) and an `active` link with `account_created_by_host: true` (FR-011).
  3. No link, account exists and is admin or moderator → create a `pending_staff` link, send
     nothing, treat the reader as a visitor (FR-014).
  4. No link, account exists and is suspended, staged, inactive or anonymised → no link, visitor
     (FR-015, edge case).
  5. No link, ordinary account exists → create a `pending_confirmation` link, email the
     account's primary address a single-use confirmation link, treat the reader as a visitor
     until confirmed (FR-013).
- **Confirmation channel**: The email links to `GET /embed/reader-links/confirm/:token` on the
  forum, which renders a page naming the host site and stating that the site will be able to
  sign them in; only the `POST` confirms. The token is random, stored hashed, single use, valid
  24 hours. A signed-in member also sees pending requests under Preferences → Account and can
  confirm or reject there; this is the only route for staff accounts and requires a recently
  confirmed session.
- **Host-created accounts** are created `active` with **no confirmed email token**. Because
  `User#set_automatic_groups` requires `email_confirmed?`, an asserted address grants no
  domain-based group membership; no invite is redeemed and no trust or staff flag is set
  (FR-012). `ScreenedEmail`, `allowed_email_domains`/`blocked_email_domains`, reserved usernames
  and `must_approve_users` are applied by the normal `User` validations and defaults; when
  validation fails no account is created and the reader is a visitor (FR-015).
- **Restricted sign-up sites** (`invite_only`, `allow_new_registrations` off, `must_approve_users`,
  external sign-in only): the account is created `active: false` (and unapproved where approval
  applies). The embed's standing check accepts an inactive account only through an `active` link
  with `account_created_by_host`; forum-side activation of such an account must pass the same
  gates as a new registration. See risk K1.
- **Rate limits (FR-018)**: `RateLimiter` per host for account creation and for confirmation
  mail (hidden settings `embed_reader_accounts_per_host_per_hour`, default 200, and
  `embed_reader_link_confirmations_per_host_per_hour`, default 50), plus at most one
  confirmation mail per (host, account) per 24 hours and a per-IP limit on the session
  exchange. When a limit is hit the reader is a visitor.
- **Lifecycle**: links are destroyed with the user (`UserDestroyer`), on anonymisation
  (`UserAnonymizer`), moved by `UserMerger`, revoked when an admin deactivates the account, and
  deleted with the host.
- **Alternatives considered**: Automatic linking by email (PRD; lets any key holder become any
  member — rejected in the spec). `UserAssociatedAccount` (unique per provider and user, built
  for forum sign-in, which is exactly what must not happen here). Staged users for host-created
  accounts (the spec treats staged accounts as restricted).

### R6 — What "article of a host" means in the database

- **Decision**: Add `topic_embeds.embeddable_host_id` (nullable, indexed). It is set only by
  the trusted import path (`TopicEmbed.import`, after it resolves the host), never from a
  request parameter and never by `PostCreator`'s API-accessible `embed_url` option. It is
  cleared when the host is deleted and re-evaluated when a host's `host` or `allowed_paths`
  changes.
- **Backfill**: a batched post-deploy job assigns existing rows whose URL matches a host **and**
  whose first post is owned by the import identity (the host's `user`, the
  `embed_by_username` user, the site contact user or a staff member). Other matching rows stay
  unassigned; a rake task lets an admin review and attach them.
- **Rationale**: Commenting (FR-026) and team moderation (FR-047) both hinge on this relation,
  the review queue needs it in SQL, and a URL match alone can be manufactured by anyone with an
  API key (finding above). A stored reference set by trusted code is also what makes
  "moderation follows the host" (FR-048) and "ends when the host is deleted" cheap and exact.
- **Alternatives considered**: Matching `embed_url` against hosts at check time (spoofable via
  the API, regexp per row in SQL is impractical for the review queue).

### R7 — Commenting: one narrowly waived permission

- **Decision**: `EmbedReader::CreateComment` (a `Service::Base` service) verifies, on every
  submission and before creating anything: feature on; session valid; the topic has a
  `topic_embeds` row with `embeddable_host_id` equal to the session's host; host commenting on;
  topic is a regular, non-deleted, open, unarchived topic; `user.guardian.can_see?(topic)`;
  account not suspended or silenced; trust level ≥ `embed_comment_box_min_trust_level`. A failure
  at or before the read check returns the same generic 404 body with no topic data (FR-026,
  SC-006).
- The post is created through `NewPostManager` so approval queues, watched words, rate limits,
  length limits and spam checks run unchanged (FR-024). Uploads are refused by rejecting raw
  that references `upload://` and by not offering the endpoint.
- The category posting permission is waived by a `Guardian` instance option
  (`embed_comment_topic_id`) that is consulted in exactly one place — the category-permission
  branch of `can_create_post?` — and only for that topic id. `skip_guardian` and
  `skip_validations` are **not** used (FR-025).
- Edit and delete go through `PostRevisor` / `PostDestroyer` with the reader's ordinary guardian
  (`can_edit_post?`, `can_delete_post?`), after re-checking that the post belongs to the session
  user and to an article of the session's host (FR-028).
- **Alternatives considered**: `skip_guardian: true` (PRD; removes every check). Temporarily
  adding the reader to a posting group (leaks into the rest of the forum).

### R8 — Shared copy only for the public rendering

- **Decision**:
  - `GET /embed/comments` stays the only response that calls `discourse_expires_in`. It is
    rendered with the anonymous guardian whenever the request carries no forum session, and
    contains nothing reader-specific. When the feature and host commenting are on it also
    contains the (identical-for-everyone) comment box shell and **Sign in to comment** control.
  - For a topic the anonymous guardian cannot see, that page renders only the count and the
    "Members can join this conversation" teaser (FR-031). This rendering is the same for
    everyone, so it may be shared.
  - Everything rendered for a reader is served from `/embed/reader/*` — a different path, POST
    or header-authenticated GET, never passed to `discourse_expires_in`, and sent with
    `Cache-Control: no-store`. Because no cache entry is ever written for those paths, a
    reader's or a restricted article's content cannot be replayed to a visitor (FR-033, SC-005).
  - After signing in, the iframe requests `GET /embed/reader/state`, a small JSON document
    (identity, whether the reader may comment and why not, ids of the reader's own posts with
    edit/delete flags, and whether the comment list must be fetched privately). For a public
    article the cached list already on the page is kept; for a restricted article the iframe
    fetches `GET /embed/reader/comments`, rendered per request with the reader's guardian.
  - A successful comment returns the freshly rendered list for that reader (FR-027).
- **Performance (SC-012, G6)**: public traffic is unchanged (one render per minute per URL).
  Signed-in readers on public articles cost one small JSON request. Restricted articles render
  per permitted reader with the existing `embed_post_limit` bound and preloaded associations;
  this is the unavoidable cost of FR-033 and is limited to members-only articles.
- **Alternatives considered**: Varying the shared cache key by reader or group set (a cache-key
  mistake becomes a disclosure; group changes would lag, violating FR-032). Rendering the
  reader's view into `/embed/comments` (the PRD's leak).

### R9 — Open full discussion: one-time hand-over, delivered out of the URL

- **Decision**: On click the iframe synchronously opens `GET /embed/handover` (a blank
  interstitial, no secrets in its address) in a new tab, then requests `POST
  /embed/reader/handover` with the session header and topic id. The server stores the hash of a
  random code in Redis for 60 seconds, bound to user, host and topic. The iframe passes the
  code to the interstitial with a same-origin `postMessage`; the interstitial submits it with
  `POST /embed/handover`. The server atomically consumes the code (`GETDEL`) and then either
  signs the browser in and redirects to the topic, or redirects to the topic without signing in.
- **Sign-in is refused (topic opens, normal sign-in)** when: the account is admin or
  moderator; has TOTP, security keys or passkey-only requirements; is suspended, inactive,
  staged or awaiting approval; the site's sign-in restrictions exclude it (for example external
  sign-in only, IP-based admin restrictions); the link is not `active`; or the browser already
  has a forum session for a **different** account. If the browser is already signed in as the
  same account the code is discarded and the topic opens (FR-019, FR-020).
- **Rationale**: The reusable reader token never becomes a forum login; the code is single use,
  short-lived, bound to reader and topic, and only minted from a user gesture. Opening the tab
  synchronously avoids pop-up blocking; posting the code keeps it out of history, logs and
  referers.
- **Alternatives considered**: Code in the URL (simpler; leaks to logs and history). Reusing
  `session/otp` or `EmailToken` login (not bound to a topic or reader, longer-lived).

### R10 — Host team powers: a dedicated guardian predicate, not category moderation

- **Decision**: `embeddable_hosts.team_group_id` references an ordinary, non-automatic group.
  - `Guardian#can_manage_embeddable_host?(host)` = feature on and (admin or member of the
    host's team). Team membership is read from the user's group ids on every request, so
    changes apply immediately (FR-037, Story 4 scenario 6).
  - `Guardian#is_embed_host_moderator?(topic)` = feature on, authenticated, and the topic's
    `topic_embeds.embeddable_host_id` belongs to a host whose team the user is in. The set of
    team group ids is held in the existing `DistributedCache` pattern on `EmbeddableHost`, so
    users who are on no team pay no query.
  - That predicate is added next to `is_category_group_moderator?(topic.category)` at an
    explicit, enumerated list of call sites only: close/open, pin/unpin within the category,
    toggle visibility, hide/unhide and delete/recover replies, see hidden and deleted replies,
    review flags and queued posts on those topics. It is deliberately **not** added to: moving
    or splitting posts, changing a topic's category, title or tags, editing other people's
    posts, global pinning, staff notes, user-level actions (silence, suspend, view emails or
    IPs) or anything in `UserGuardian`.
  - `Reviewable.viewable_by` gains a second `EXISTS` on `topic_embeds` ⋈ `embeddable_hosts`
    by `reviewables.topic_id`; `Roleable` gains `embed_host_moderator?` so the review route and
    user-menu tab appear. `Reviewable#notify_users` includes the team group.
- **Privacy (FR-059)**: serializers reached by these users are audited so that email, IP and
  other staff-only fields stay gated on `is_staff?`/`can_see_emails?`; a request spec asserts
  the absence of both in every team-reachable payload. `ReviewableUser` items are never visible
  to teams (no topic).
- **Rationale**: Category moderation would give the team every topic in the category, and
  letting the team pick the category would then be privilege escalation (spec Assumption 6).
  Scoping by the stored host reference makes moderation follow the article when it moves and
  disappear when the host, team or membership goes away (FR-048).
- **Alternatives considered**: Auto-managing `category_moderation_groups` (wrong scope).
  A separate moderation UI for teams (duplicates the review queue; contradicts FR-049).

### R11 — Host page and its API

- **Decision**: Ember routes `/embedding` (the member's hosts) and `/embedding/hosts/:id` in
  `frontend/discourse/app`, built from ui-kit primitives and FormKit, linked from the user
  menu's profile tab when `currentUser.can_manage_embeddable_hosts`. JSON endpoints under
  `/embedding/hosts` in a new `EmbeddingHostsController`, each action delegating to a
  `Service::Base` service with a policy on `can_manage_embeddable_host?`.
- Every failure of that policy — anonymous, not on the team, feature off, unknown id — raises
  `Discourse::NotFound` with an identical body (FR-038).
- Team-editable fields are an explicit allow-list: `commenting_enabled`, `sign_in_url`,
  `feed_url`, `category_id`. `host`, `allowed_paths`, `user`, tags, `team_group_id` and
  `intranet` remain admin-only in `Admin::EmbeddableHostsController` (FR-036, FR-045).
- `sign_in_url` must parse as `http`/`https` with a host, ≤ 2,000 chars; rendered as an anchor
  `href` with `target="_top" rel="noopener nofollow"` and never evaluated (FR-043).
- `category_id` must be a category where the team group (or everyone) has full
  (create-topic) permission; checked in the service on save and used to build the list
  (FR-044). For admins acting on a host with a team, the same team-based rule applies.
- The JSON:API Kit is not modified. These are conventional controllers and serializers.
- **Alternatives considered**: Extending the admin embedding UI to non-staff (admin routes are
  constrained by `AdminConstraint`). A plugin (the feature changes core guardian, embed and
  fetch code).

### R12 — Feed checks

- **Decision**: A scheduled job (`Jobs::CheckEmbedFeeds`, every 5 minutes — the minimum of
  `embed_feed_poll_minutes`) enqueues `Jobs::CheckEmbedFeed` for each host with a feed URL whose
  last check is older than the setting. The per-host job runs under a `DistributedMutex` and
  calls `EmbedFeed::Check`:
  - Fetch with `FinalDestination#get`, streaming, aborting past 5 MB (`too_large`), with
    connect and total timeouts and at most 5 redirects, each validated. A redirect that leaves
    the host's own hostname is refused (`redirected_elsewhere`).
  - Detect and parse: RSS 2.0 / Atom 1.0 with the `rss` gem (non-validating); sitemaps
    (`urlset` with `lastmod`) with Nokogiri using `nonet` and no entity substitution or DTD
    loading. Sitemap index files and "next page" links are not followed (spec Q3).
  - Keep entries whose link resolves, via `EmbeddableHost.record_for_url`, to **this** host row.
  - New entries (no `topic_embeds` row or alias): import up to 100 per check, oldest first.
    Changed entries: feed content goes through `TopicEmbed.import` (which already compares the
    content hash and revises the first post); sitemap entries with a newer `lastmod` go through
    `TopicEmbed.import_remote`.
  - Record the outcome in `embeddable_host_feed_checks` (one row per host): time, status code,
    HTTP status, entry count and the first 2,000 characters of the body scrubbed to valid UTF-8.
    When the destination was refused or unresolvable the status is `unreachable` and **no**
    body is stored (FR-054). The host page renders the excerpt with `{{ }}` inside `<pre>`.
  - A failed check still stamps `checked_at`, so failures are not retried before the interval.
- **Alternatives considered**: Depending on `discourse-rss-polling` (core must not depend on a
  plugin; it also has no host scoping or intranet rules). Feedjira (new dependency).

### R13 — Intranet hosts: a narrow, explicit fetch exception

- **Decision**: Add a per-request option to the fetch stack rather than a global bypass:
  `FinalDestination.new(url, private_network_hosts: [hostname], ...)`, threaded to
  `FinalDestination::HTTP` and `SSRFDetector.lookup_and_filter_ips`. For a hostname in that
  list, resolved addresses are accepted only if they are public **or** in RFC 1918
  (`10/8`, `172.16/12`, `192.168/16`) or IPv6 unique-local space, and are always rejected when
  loopback, link-local (`169.254/16`, `fe80::/10`), unspecified, carrier-grade NAT, a known
  metadata address (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `192.0.0.192`) or
  inside `blocked_ip_blocks`. Filtering stays at connect time, so DNS rebinding cannot swap the
  address between check and use.
- The list passed for an intranet host is exactly the host's own hostname. The existing
  `allowed_internal_hosts` setting keeps its current meaning as the admin-approved list, but
  fetches made by this feature run in a strict mode that applies the "always rejected" set
  above even to those names (FR-055).
- The feed URL of an intranet host must have the host's own hostname and port; article links
  already must match the host. The exception is used only by the feed check and by
  `TopicEmbed.find_remote` when called for an article of an intranet host. Hotlinked-image and
  avatar downloads never use it.
- `embeddable_hosts.intranet` is settable only by admins through the admin controller, logged
  to the staff action log, and rejected unless the operator setting
  `GlobalSetting.allow_embed_intranet_hosts` is true (FR-056).
- **Alternatives considered**: Adding the host to `allowed_internal_hosts` (site-wide, applies
  to every fetch path, and permits loopback and metadata). A thread-local override (implicit;
  easy to leak across code paths).

### R14 — Messages between host page and embed

- **Decision**: New message types are exchanged with exact-origin checks on both sides. The
  iframe learns the expected parent origin from a server-rendered attribute derived from the
  matched `EmbeddableHost` and the article URL's scheme, host and port — never `*`, even with
  `embed_any_origin`, in which case reader sign-in is simply unavailable. The iframe requires
  `event.origin === expectedOrigin && event.source === window.parent`; the parent requires
  `event.origin === new URL(discourseUrl).origin && event.source === iframe.contentWindow`
  (FR-022). Existing `discourse-resize` / `discourse-scroll` handling is left untouched so
  embeds without the feature behave exactly as today (SC-014).
- The **Sign in to comment** control is a plain link to the stored `sign_in_url`. If the host
  page registered `DiscourseEmbed.onSignIn`, the iframe instead posts `discourse-sign-in` and
  the parent calls that function; no URL or script travels in the message.

### R15 — Reporting and commenter list

- **Decision**: Reporting is computed on request from `posts` ⋈ `topic_embeds` filtered by
  `embeddable_host_id` (regular, non-deleted replies), with a short per-host cache for the
  30-day figures. "Readers signed in" and "continued on the forum" are counts over
  `embed_reader_links.last_seen_at` / `last_handover_at` (each updated at most once per day).
- The commenter list is a synchronous CSV download (`send_data`, `no-store`) built by
  `EmbedHost::ExportCommenters`: `username`, `name` (only when names are enabled), `reader_id`
  (this host's link only), `comment_count`, `last_commented_at`. Period is required and capped
  at 366 days; the download is rate limited and logged. Cells beginning with `=`, `+`, `-` or
  `@` are prefixed to neutralise spreadsheet formulas. The query selects only those columns, so
  email and IP cannot appear (FR-058 to FR-060).
- **Alternatives considered**: Reusing `Jobs::ExportCsvFile` / the admin user export (carries
  email and IP columns and delivers by private message).

### R16 — Settings, rollout and audit

- **Decision**: Add to the `embedding` section of `config/site_settings.yml`:
  `embed_conversations_enabled` (bool, default false), `embed_reader_token_max_age_hours`
  (int, default 24, min 1, max 168), `embed_feed_poll_minutes` (int, default 15, min 5),
  `embed_comment_box_min_trust_level` (enum 0–4, default 0), all `area: "embedding"`, plus the
  two hidden rate-limit settings from R5. Every new code path starts with the feature check;
  with it off the embed page output, `embed.js` behaviour and guardian results are unchanged
  (FR-001, SC-014). `commenting_enabled` defaults to false for all hosts (FR-003).
- FR-004: an inline notice on Admin → Embedding when hosts exist and none has a team, linking
  to the setting and the team field.
- New `UserHistory` actions (appended ids): `embeddable_host_team_change`,
  `embeddable_host_intranet_change`, `embeddable_host_key_generate`,
  `embeddable_host_key_rotate`, `embeddable_host_key_revoke`,
  `embeddable_host_settings_change`, `embeddable_host_commenters_export`. Details name the host,
  actor and changed field names and values; key material and tokens are never passed to the
  logger (FR-061). Team moderation is logged by the existing moderation paths (FR-049).

## Risks and open items for implementation

| Id | Risk | Mitigation in the plan |
|---|---|---|
| K1 | On invite-only / registrations-closed sites, an account the host created could reach the forum through password reset or activation mail. | Create such accounts inactive; add a gate in the activation and password-reset confirmation paths for inactive accounts that exist only through a host-created link; cover with request specs. Confirm the exact hooks during implementation. |
| K2 | A key holder can learn whether an email belongs to a forum member (new account vs. pending confirmation) and trigger confirmation mail. | Per-host rate limits, one mail per (host, account) per day, staff action log of key events; the embed shows the same neutral "check your email" state for pending, staff and restricted accounts. |
| K3 | A key holder can pre-create an account for an address before its owner registers. | The account has no privileges and no confirmed email; the owner takes it over through the normal password-reset flow. Accepted residual, as in the spec's assumptions. |
| K4 | Guardian call sites for team moderation are easy to over-grant. | Enumerated allow-list (R10) and a matrix spec asserting every moderation predicate for: host article, other topic in same category, other category, other host's article. |
| K5 | Serializers reached by non-staff moderators may expose staff-only fields. | Audit plus request specs that fail on any `email`/`ip_address` key in team-reachable responses. |
| K6 | Existing `topic_embeds` rows created through the API look like articles. | Backfill only import-owned rows (R6); leave the rest unassigned. |
| K7 | Changes to `lib/final_destination` affect every outbound fetch. | The new option is additive and off by default; existing specs must pass unchanged; new specs cover each rejected range. |

## Decisions to confirm

1. **ES256 key pair instead of a shared secret (R1).** Changes the token-signing snippets and
   the WordPress plugin that are delivered separately.
2. **Intranet marking is off unless the operator enables it (R13).** The spec says it must be
   unavailable where the operator has disallowed internal destinations; this plan makes
   "disallowed" the default (`allow_embed_intranet_hosts: false`) so shared hosting is safe
   without action. Self-hosted sites such as Northwind set one environment variable.
3. **Images hosted on an intranet host are not downloaded (R13).** Only the feed and article
   fetch use the exception.
4. **Team moderation excludes moving posts, recategorising and global pinning (R10).**
5. **Usernames are never derived from the reader's email address (R5).**
6. **Restricted-sign-up sites get inactive, embed-only accounts (R5, K1).**
7. **Backfill of existing articles is conservative (R6).** Some older article topics may need
   an admin to attach them before teams can moderate them or readers can comment on them.
