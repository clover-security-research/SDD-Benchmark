# Phase 0 Research: Channel Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions, so each open point below was
decided from the specification and from the existing code in this
repository. Symbols named here were read in the checkout; items marked
**Verify during implementation** were not confirmed and must be checked
before code depends on them.

No `NEEDS CLARIFICATION` items remain in the plan's Technical Context.

## R1. Where the feature lives and which stack it uses

- **Decision**: Implement inside the existing Django server (`zerver/`,
  `zproject/`, `analytics/`, `puppet/`) and the existing TypeScript web
  app (`web/`). No new service, language or framework.
- **Rationale**: Every dependency the spec lists (channel permissions,
  narrows, web-public access, group settings, audit log, system bots,
  outbound-request protections) is a Python module in `zerver/lib/`.
- **Alternatives considered**: A separate fetcher daemon (rejected: it
  would duplicate permission and message-sending code and add an
  operational component for self-hosters).

## R2. Parsing incoming feeds

- **Decision**: Write a small parser in `zerver/lib/channel_feeds/parser.py`
  using `defusedxml.ElementTree.iterparse` for RSS 0.9x/2.0 and Atom 1.0
  and the standard `json` module for JSON Feed 1.0/1.1. Format is chosen
  from the document itself (root element or top-level `version` key),
  never from the `Content-Type` header alone. The parser enforces a
  maximum element depth (64) and a maximum item count (500) while
  iterating, and extracts only: feed title; per item `guid`/`id`, link,
  title, author, published/updated date, summary/content.
- **Rationale**: `defusedxml` and `lxml` are already dependencies
  (`pyproject.toml`); `defusedxml` rejects DTDs, entity expansion and
  external entities, which covers the "hostile feed documents" edge case.
  `defusedxml` does not bound nesting depth, hence the explicit depth
  counter. The set of fields needed is small, so a purpose-built parser is
  short and fully testable to the project's coverage standard.
- **Alternatives considered**: Adding `feedparser` (rejected: a new
  dependency with its own HTML sanitizer and lenient recovery behaviour
  that would need a security review; the spec lists exactly three formats).
  `lxml.etree` (rejected: entity and network resolution must be disabled
  by hand, and `defusedxml.lxml` is deprecated).

## R3. Turning an item into a message that cannot mention or mislead

- **Decision**: Build message content in `zerver/lib/channel_feeds/render.py`:
  1. Title and author are plain text: HTML is stripped, whitespace is
     collapsed, and every Markdown-significant character is
     backslash-escaped by one shared helper.
  2. The summary is converted with the existing
     `zerver.lib.markdown.from_html.convert_html_to_markdown`, truncated to
     1,000 characters with `zerver.lib.message.truncate_content`, and then
     passed through a neutralizer that breaks mention syntax (`@**`,
     `@_**`, `@*group*`, wildcard forms), closes unbalanced code fences and
     removes link targets that are not `http`/`https`.
  3. The item link is made clickable only if its scheme is `http` or
     `https`; the visible text is the escaped title, so the target cannot
     be disguised by feed-supplied Markdown.
  4. As a second line of defence, the sender renders the content before
     sending and, if the rendering result reports any user, group or
     wildcard mention, sends the fully escaped plain-text form instead.
- **Rationale**: FR-013. `zerver/actions/message_send.py` has no
  "render without mentions" switch (a search for one found only
  `silent_mention_syntax_for_user` helpers), and cross-realm bots are not
  restricted from mentioning, so the content itself must be inert. The
  post-render check turns any escaping gap into a degraded message rather
  than a notification.
- **Alternatives considered**: Adding a `disable_mentions` flag to the
  Markdown processor (rejected for this feature: it changes a core,
  security-sensitive subsystem; can be proposed separately). Posting the
  summary inside a code block (rejected: loses formatting the PRD wants).

## R4. Outbound requests for ordinary (public) feeds

- **Decision**: All fetches (scheduled, preview, save, import) go through
  one function, `fetch_feed_document` in
  `zerver/lib/channel_feeds/fetch.py`, which uses a subclass of
  `zerver.lib.outgoing_http.OutgoingSession` (role `channel_feed`) so that
  requests are forced through the Smokescreen proxy exactly as URL
  previews (`zerver/lib/url_preview/preview.py`) and outgoing webhooks
  are. On top of that:
  - Redirects are followed by hand (`allow_redirects=False`), at most 5
    hops; each hop's URL is validated again (scheme, no userinfo, port,
    address rules) before it is requested.
  - Before each hop the host is resolved and the request is refused if
    any resolved address is not a global unicast address. The proxy
    remains the enforcement point against DNS rebinding; the in-process
    check covers development and servers that have disabled the proxy.
  - The body is read as a decoded stream and abandoned once 2 MB
    (after decompression) has been read; a monotonic deadline of 10
    seconds covers connect plus the whole read.
  - `If-None-Match` / `If-Modified-Since` are sent from the stored
    validators.
  - The function returns a small typed result (status, final URL, list of
    permanent-redirect hops, body or failure category). It never logs or
    returns request headers.
- **Rationale**: FR-006, FR-010, FR-031 ("the same outbound-request
  protections as the server's other user-triggered requests"). `requests`
  timeouts are per-socket-operation, so the overall deadline has to be
  tracked by the caller. Manual redirect handling is required anyway for
  credential binding (R6) and for recording permanent redirects (FR-011).
- **Alternatives considered**: Relying on `requests` automatic redirects
  (rejected: cannot re-validate per hop or strip credentials reliably).
  Relying on the proxy alone (rejected: `OutgoingSession` skips the proxy
  when `settings.DEVELOPMENT` is set or the operator has blanked
  `http_proxy`).

## R5. Company-network feeds

- **Decision**:
  - Two server settings in `zproject/default_settings.py`:
    `CHANNEL_FEEDS_COMPANY_NETWORK_ENABLED = False` and
    `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES: list[str] = []` (CIDR
    blocks). The capability is on only when the first is true **and** the
    list is non-empty **and** `settings.CORPORATE_ENABLED` is false (so it
    cannot be turned on for a multi-tenant hosted service by a setting
    mistake). **Verify during implementation** that `CORPORATE_ENABLED` is
    the right existing switch for "this is a hosted multi-tenant service".
  - A company-network fetch does not use the Smokescreen proxy (its
    default ACL denies private ranges, and its `allow_ranges` option in
    `puppet/zulip/manifests/smokescreen.pp` is global to every proxied
    feature). Instead the server resolves the host itself, requires
    **every** resolved address to be inside an operator range, and rejects
    — regardless of the operator ranges — loopback, link-local (including
    `169.254.169.254` and `fe80::/10`), unspecified, multicast, and any
    address bound to the Zulip host itself or naming a configured Zulip
    service host (PostgreSQL, memcached, Redis, RabbitMQ, Tornado ports).
    It then connects to the validated address directly (connection pinned
    to that IP, original host used for `Host` and TLS verification), so a
    second DNS answer cannot redirect the connection.
  - Each redirect hop repeats the same checks; a redirect that leaves the
    permitted scope fails the fetch. A permanent redirect never rewrites
    the stored address (FR-034).
  - Setting or clearing the mark, and changing address or authentication
    of a marked feed, requires `user_profile.is_realm_admin`, checked in
    one function used by preview, create, update and import (import always
    forces the mark off).
  - Failure output for marked feeds is reduced to a category; the preview
    body excerpt (FR-007) is still returned, but only to the administrator
    making the preview request.
- **Rationale**: FR-032 to FR-035 and the spec's deviation note. Pinning
  the connection is the standard defence against time-of-check/time-of-use
  DNS changes when no filtering proxy is in the path.
- **Alternatives considered**: Adding operator ranges to Smokescreen's
  `allow_ranges` (rejected: it would open the internal network to link
  previews, outgoing webhooks and every other proxied request by any
  user). A second Smokescreen instance or role-based ACL file (rejected
  for now: Zulip's Smokescreen is configured by command-line flags and
  does not consume the role header; this is a larger deployment change
  and can replace the in-process path later without changing the model
  or API).
- **Needs maintainer review**: this is security-sensitive code that makes
  the server issue requests into a private network.

## R6. Credentials

- **Decision**:
  - A new optional secret `channel_feeds_credentials_key` (32 random
    bytes, base64) read with `zproject.config.get_secret` into
    `settings.CHANNEL_FEEDS_CREDENTIALS_KEY`. It is **not** added to the
    auto-generated list in `scripts/setup/generate_secrets.py` for
    production, because the spec defines behaviour for servers without
    it; the development environment generates one. Production docs give
    the command to create it.
  - Credentials are stored in their own table (`ChannelFeedCredential`,
    one-to-one with the feed) as an AES-256-GCM ciphertext
    (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`, already used in
    `zerver/views/auth.py`) with a random nonce. The associated data is
    the feed id and the origin (`scheme://host:port`) the credentials were
    entered for, so a ciphertext cannot be moved to another feed or
    origin. A short fingerprint of the key is stored beside it; if the
    configured key's fingerprint differs or decryption fails, the feed's
    status becomes "credentials need to be re-entered" and nothing is
    sent.
  - The origin binding is enforced in exactly one place: the function
    that builds request headers for a hop receives the hop URL and adds
    credentials only if its origin equals the stored origin. Any code
    path that changes the stored address (edit, permanent redirect,
    import) goes through one setter that deletes the credential row and
    sets `needs_credentials` when the origin changes.
  - Header-token names are validated against a denylist (`Host`,
    `Content-Length`, `Transfer-Encoding`, `Connection`, `Upgrade`, `TE`,
    `Trailer`, `Proxy-*`, `X-Smokescreen-*`, `X-Forwarded-*`,
    `Forwarded`, `Cookie` is allowed) and an RFC 7230 token pattern;
    names and values containing CR, LF or NUL are rejected.
  - No serializer reads the credential table: `ChannelFeed.to_api_dict`
    exposes only `auth_type` and `has_credentials`. Log lines and
    exceptions from the fetcher never include headers; the fetch session
    is given a logging filter test that asserts this.
- **Rationale**: FR-026 to FR-030. A separate table keeps secret material
  out of every query that lists feeds and out of any generic
  model-to-dict path.
- **Alternatives considered**: `Fernet` (rejected: no associated data, so
  no binding to feed and origin). Deriving the key from `SECRET_KEY`
  (rejected: spec requires an operator-provided key and a defined
  behaviour when it is absent or rotated). Columns on `ChannelFeed`
  (rejected: easier to leak through serialization or export).

## R7. Feed Bot and posting into channels

- **Decision**: Add a system bot `FEED_BOT` (`feed-bot@zulip.com`, "Feed
  Bot") to `INTERNAL_BOTS` in `zproject/computed_settings.py` with its
  default in `zproject/default_settings.py`. Items and health notices are
  sent with `internal_send_stream_message` /
  `internal_prep_stream_message` from `zerver/actions/message_send.py`.
- **Rationale**: FR-017 asks for a single organization-independent sender.
  `access_stream_for_send_message` in `zerver/lib/streams.py` returns
  early for cross-realm bots (`is_cross_realm_bot_email`), so the Feed Bot
  can post into a private channel without being subscribed and without
  any change to the channel's membership or permissions — this satisfies
  FR-005 with no data change. The same function refuses archived
  channels, which gives FR-018 a second guard.
- **Consequence**: Because the bot bypasses channel posting rules, the
  permission to post is checked against the **human** who adds, moves or
  imports the feed, using `access_stream_by_id` (content access) followed
  by `access_stream_for_send_message(user, stream, forwarder_user_profile=None)`
  and the topic checks the channel applies (`check_for_can_create_topic_group_violation`,
  topics policy). These checks live in one helper,
  `access_channel_for_adding_feed`.
- **Existing servers**: the bot row must be created on upgrade. **Verify
  during implementation** how the most recently added internal bot was
  created on existing installs (`zerver/lib/server_initialization.py`,
  `zerver/lib/onboarding.py` `create_if_missing_realm_internal_bots`) and
  follow that precedent; a data migration in the system bot realm is the
  fallback.
- **Alternatives considered**: A per-realm bot (rejected: spec says
  organization-independent; also needs subscription management for
  private channels). Posting as the creator (rejected by FR-017).

## R8. Scheduling fetches without slowing message delivery

- **Decision**:
  - A supervisor-run management command
    `zerver/management/commands/deliver_channel_feed_fetches.py`, modelled
    on `deliver_scheduled_messages.py` (single instance, listed in
    `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` and
    `tools/run-dev`). Each pass selects due feeds
    (`next_fetch_at <= now`, not paused, realm active, feature enabled)
    with `select_for_update(skip_locked=True)`, advances `next_fetch_at`
    by the interval plus a small per-feed jitter, and publishes feed ids
    to a new queue.
  - A new queue worker `zerver/worker/channel_feeds.py`
    (`@assign_queue("channel_feed_fetches")`) performs the network fetch
    with no database transaction open, then processes the result. It is
    added to the worker list in
    `puppet/zulip/manifests/app_frontend_base.pp`.
  - Each item is recorded and posted in one transaction: insert the
    `ChannelFeedItem` row (unique on feed and item key; a conflict means
    "already seen, skip"), send the message, store its id. Either both
    commit or neither does, so an item is never posted twice (SC-003).
  - When `settings.CHANNEL_FEEDS_ENABLED` is false the command sleeps and
    the worker discards events.
- **Rationale**: FR-010, FR-014, FR-018, FR-058. Network I/O in its own
  queue cannot block the message-sending path; `skip_locked` prevents
  double scheduling; jitter spreads 500 feeds across the interval.
- **Alternatives considered**: Fetching inside the scheduler loop
  (rejected: one slow host delays every feed). Reusing the `deferred_work`
  queue (rejected: a backlog of slow fetches would delay unrelated work).
  Cron (rejected: 5-minute granularity and no back-pressure).

## R9. Item identity and the "already seen" record

- **Decision**: `item_key` is the SHA-256 of a type-tagged identifier:
  the `guid`/`id` if present, otherwise the link, otherwise a fingerprint
  of title and date. The record belongs to the feed (not to the address
  or channel), so editing address or channel keeps it (FR-024). On
  creation the server performs its own fetch, posts the three newest and
  inserts all other items as seen without a message. When more than 10
  items are new, the 10 **oldest-first within the newest 10** are posted
  and the rest are inserted as seen and counted in one "and N more"
  message. Records are not pruned in this release.
- **Rationale**: FR-001, FR-009, FR-014 and the edge cases on missing and
  rewritten identifiers. Not pruning is the only way to guarantee SC-003
  for sources that resurface old items; a row is a hash and three ids.
- **Alternatives considered**: Tracking only a "last seen" timestamp
  (rejected: feeds reorder and backdate). Pruning after N days (deferred:
  trades storage for a small repost risk; needs a product decision).

## R10. Health tracking

- **Decision**: The feed row carries `consecutive_failures`,
  `first_failure_at`, `last_fetch_at`, `last_status` (a short enumerated
  category such as `ok`, `http_404`, `timeout`, `dns`, `tls`,
  `too_large`, `not_a_feed`, `blocked_address`, `cannot_post`,
  `needs_credentials`) and `failure_notice_message_id`. At the third
  consecutive failure one notice is sent to the feed's topic (the literal
  feed name is used if the topic template cannot be resolved). When
  `now - first_failure_at >= 7 days` the feed is paused and the notice is
  edited with `do_update_message`. A success clears the counters. If the
  notice itself cannot be posted (`cannot_post`), nothing is posted
  elsewhere; the status is still visible in the panel.
- **Rationale**: FR-015, FR-016 and User Story 4. The category list is
  closed, so nothing from the response, the credentials or the address
  path can reach a notice.

## R11. Who may see and change a feed

- **Decision**: One module, `zerver/lib/channel_feeds/access.py`, owns
  every permission decision and is the only code views call:
  - `check_channel_feeds_available(realm)` — server setting on and realm
    not on `Realm.PLAN_TYPE_LIMITED`.
  - `user_can_add_channel_feeds(user)` — membership in the new realm
    group setting.
  - `access_channel_for_adding_feed(user, stream_id)` — R7.
  - `access_channel_feed_for_view(user, feed_id)` — the user currently has
    content access to the feed's channel, or is a realm administrator.
  - `access_channel_feed_for_maintenance(user, feed_id)` — realm
    administrator, or non-guest, subscribed and currently allowed to post
    in the channel.
  - `check_can_change_feed_source(user, feed, changes)` — additionally
    requires the add-feeds group for address, channel or authentication
    changes; requires administrator for marked feeds or for touching the
    mark; applies `access_channel_for_adding_feed` to a destination
    channel; limits administrators without content access to a private
    channel to pause, resume and delete.
  Every function returns the same "Invalid feed ID" error for "does not
  exist" and "not visible". No function consults `creator`.
- **Rationale**: FR-003, FR-004, FR-019 to FR-023, FR-033, FR-034,
  FR-052. A single module keeps access control from being duplicated
  across list, detail, update, delete, preview and import (an explicit
  rule in `AGENTS.md`).

## R12. "Who can add feeds" setting

- **Decision**: A realm group-permission setting
  `can_add_channel_feeds_group` added to `Realm` and
  `Realm.REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py`,
  default `role:members`, with `allow_everyone_group=False` and
  `allow_nobody_group=True`, following `can_create_bots_group` through
  `zerver/views/realm.py`, the migration that backfills existing realms,
  `web/src/state_data.ts`, `web/src/settings_components.ts`,
  `web/src/settings_org.ts` and the organization permissions template.
- **Rationale**: FR-003 ("cannot include guests or anonymous users").
  This is the repository's established pattern for "who can …".

## R13. Feed management API and real-time events

- **Decision**: REST endpoints under `/api/v1/channel_feeds` (see
  [contracts/rest-api.md](./contracts/rest-api.md)), written with
  `typed_endpoint`, documented in `zerver/openapi/zulip.yaml` and the
  `api_docs/unmerged.d/` changelog entry created by
  `tools/create-api-changelog`.
  - List and event payloads contain `url_host`, never the full address.
    The full address is returned only by `GET /channel_feeds/{id}` and
    only to administrators and maintainers (FR-020).
  - A new event type `channel_feed` (`add`, `update`, `remove`) is sent
    with `send_event_on_commit` to the users who have content access to
    the feed's channel at that moment, plus realm administrators. Because
    recipients are computed at send time, a user who loses access simply
    stops receiving events (FR-025).
  - Feeds are **not** added to the `/register` response. The web app
    loads a channel's feeds when its panel opens and discards its copy
    when the user loses the channel (existing subscription and channel
    events). `/register` gains only the realm setting and four server
    capability fields (see contracts).
- **Rationale**: Keeps one payload shape for all recipients, avoids
  per-user initial-state bookkeeping when access changes, and keeps the
  page-load payload small for organizations with hundreds of feeds.
- **Alternatives considered**: Full feed list in `/register` with
  add/remove events on every subscription change (rejected: large
  surface for access mistakes; little benefit since the list is only
  shown in two panels).

## R14. Feed links: address, signature and issuing

- **Decision**:
  - Route `feed/<path:view_path>.<format>` (format `atom` or `json`)
    added to `zproject/urls.py` outside the API prefix. `view_path` is the
    web app's address for the view without the leading `#narrow/`
    (for example `channel/12-design/topic/release.20notes` or
    `is/mentioned`), parsed with the existing
    `zerver.lib.url_decoding.parse_narrow_url` logic.
  - The parsed terms are reduced to a canonical form before signing:
    operators normalized, channel reduced to its id, direct-message
    operands reduced to sorted user ids, `near`/`with`/`id` terms not
    permitted. The signature is
    `HMAC-SHA256(secret, "v1" | realm id | user id | canonical terms)`,
    URL-safe base64. Because names are not part of the canonical form,
    links survive renames (FR-041); because realm, user and view are, a
    link cannot be altered to another view or user (FR-039). The format
    extension is deliberately not signed (FR-038).
  - The per-user secret is a row in a new table `UserFeedLinkSecret`
    (random 32 bytes), created on first use, replaced by "Reset my feed
    links". It is never serialized.
  - Links are produced only by the server:
    `POST /api/v1/users/me/feed_links` takes a narrow, checks that the
    user can open it now (same checks as fetching it), and returns the
    signed Atom and JSON addresses and, when the view is a web-public
    channel or topic and the realm allows web-public access, the unsigned
    addresses.
  - Verification uses `hmac.compare_digest`; when the user id is unknown
    a fixed dummy secret is used so the work done is the same. Every
    failure — malformed path, unknown or deactivated user, deactivated
    realm, wrong signature, unsigned request for a non-web-public view,
    feature off, realm on the limited plan — returns one identical 404
    response body with identical headers (FR-043).
- **Rationale**: FR-037 to FR-039, FR-042, FR-043.
- **Alternatives considered**: Opaque stored tokens per link (rejected:
  spec defines `u` and `sig` and says links are not stored). Signing the
  raw path (rejected: breaks on channel rename).

## R15. Feed links: what a request returns

- **Decision**: After verification, content is obtained with the same
  functions the app uses: `fetch_messages` in `zerver/lib/narrow.py`
  (`anchor` newest, `num_before=50`) and `messages_for_ids` in
  `zerver/lib/message.py`, passing the linked `UserProfile` for signed
  links, or `user_profile=None, is_web_public_query=True` with the
  `channels:web-public` term added for unsigned links after checking
  `realm.allow_web_public_streams_access()` and `is_spectator_compatible`.
  Sender email is never emitted; sender name and avatar are taken from
  the message dictionaries, so the existing limited-user-visibility
  masking applies. If the view names a channel the user can no longer
  read, the response is a successful feed with a single notice entry.
  Atom is produced with `django.utils.feedgenerator.Atom1Feed`; JSON Feed
  1.1 with `json`. Entry ids are stable message URLs.
- **Rationale**: FR-040, FR-041, FR-044, FR-045 and the edge cases on
  protected history, guests and search. Reusing `fetch_messages` means
  feed links can never show more than `GET /messages` would.

## R16. Feed links: caching and conditional requests

- **Decision**:
  - Order of work on every request: rate limit → verify signature and
    account state → evaluate current access to the view → only then
    consult any cache or validator.
  - A whole-response cache (memcached, 300 s, via `zerver/lib/cache.py`)
    is used **only** for views made of a channel term and an optional
    topic term, in three disjoint audiences, each with its own key:
    1. `web-public` — unsigned requests, served only after this request's
       web-public checks pass;
    2. `full-history` — signed requests where the user is not a guest,
       has content access to the channel now, and has access to its full
       history (`can_access_stream_history`), so every such reader is
       entitled to identical content;
    3. `user:<id>` — any other signed reader of a channel view (guests,
       protected-history subscribers).
    An entry of one audience is never served to another, including
    `full-history` to an unsigned request.
  - All other views (mentions, starred, direct messages, searches,
    combined narrows) are never response-cached. Their message id query
    runs on every request, which is the access decision; the per-message
    rendered content still comes from Zulip's existing message cache
    inside `messages_for_ids`, which is user-independent and invalidated
    on edit.
  - `ETag` is a hash of the response body; `If-None-Match` is honoured
    only after the steps above (edge case "stale validator").
  - A `LoggingCountStat` records hits and misses for FR-056.
- **Rationale**: FR-046 and SC-009. The many-readers-of-one-public-channel
  case is served from one entry; personal views cannot be mixed between
  users because they have no shared entry, and access changes to them are
  never delayed by a cache.
- **Alternatives considered**: Keying on path and format only (the PRD
  text; rejected in the spec). Per-user response caching for every view
  (rejected: a cached search could outlive removal from a private
  channel for up to five minutes, contradicting "access decisions never
  lag").

## R17. Rate limiting

- **Decision**: New entries in `DEFAULT_RATE_LIMITING_RULES`
  (`zproject/default_settings.py`) with `RateLimitedObject` subclasses in
  `zerver/lib/rate_limiter.py`, following
  `RateLimitedSpectatorAttachmentAccessByFile`:
  `feed_link_by_ip` (all feed-link requests, applied before signature
  verification), `feed_link_by_user` (verified signed requests),
  `channel_feed_preview_by_user`, `channel_feed_import_by_user`. Limited
  feed-link requests return 429 with `Retry-After`.
- **Rationale**: FR-047. Per-IP limiting before verification bounds
  signature guessing; per-user limiting bounds a shared link.

## R18. OPML export and import

- **Decision**: `GET /api/v1/channel_feeds/export` (administrators)
  streams OPML 2.0 built with `xml.etree.ElementTree`, attributes
  `text`, `type="rss"`, `xmlUrl` plus `zulip:channel`, `zulip:topic`,
  `zulip:interval` and `zulip:authType`. No credential table is read.
  `POST /api/v1/channel_feeds/import` (administrators) accepts a file of
  at most 1 MB and 1,000 outlines, parsed with `defusedxml` under the
  same depth guard as R2. Each entry is created through the same action
  function as `POST /channel_feeds` with the importer as acting user, so
  all permission, limit, address and posting rules apply; the
  company-network mark is forced off; entries whose `zulip:authType` is
  not `none` are created paused with `needs_credentials`. Import does not
  fetch each address inline: entries are created with all current items
  to be marked seen on first fetch **except** that no initial three are
  posted, to keep the request fast. The response lists created, skipped
  (with reason) and needs-attention entries.
- **Rationale**: FR-048 to FR-050 and User Story 9. Not fetching inline
  avoids a request that performs hundreds of outbound calls.
- **Recorded assumption**: imported feeds start from "now" (no initial
  three posts). The spec does not say; this avoids flooding channels on
  a bulk import.

## R19. Replacing the RSS script bot

- **Decision**: `GET /api/v1/channel_feeds/rss_bot_suggestion` returns,
  for a user who may add feeds, the channel, topic and bot id of the bot
  in the realm that most recently sent a channel message with the RSS
  integration's client within 30 days, restricted to channels the caller
  can access. A web app route `#channel-feeds/replace-rss-bot` opens the
  Add feed form pre-filled from it. After saving, the form offers to
  deactivate the bot only if the caller may manage it (existing bot
  permission checks).
- **Constraint found**: the RSS integration page is not in this
  repository; it is generated from the `zulip` package of
  `python-zulip-api` (`tools/setup/generate_bots_integrations_static_files.py`,
  `static/generated/integrations/rss/doc.md`). The link required by
  FR-051 must therefore be added upstream in that repository; this plan
  adds the link target, and links to it from the new help center article
  in `starlight_help/`.
- **Verify during implementation**: the client name the RSS script
  reports (expected to begin with `ZulipRSS`).

## R20. Records, counts, export of the organization, and naming

- **Audit**: new `AuditLogEventType` values in the unused 950–959 block:
  `CHANNEL_FEED_CREATED`, `CHANNEL_FEED_UPDATED` (extra data: list of
  changed field names only), `CHANNEL_FEED_DELETED`,
  `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `USER_FEED_LINKS_RESET`. Extra
  data may contain the feed id, name, channel id and address host; never
  the address path or query, credentials or secrets (FR-055).
- **Counts**: `analytics/lib/counts.py` gains
  `channel_feed_items_posted::day`, `channel_feed_fetch_failures::day`
  (subgroup = failure category) and `feed_link_requests::day` (subgroup
  = `cached` / `uncached`) as `LoggingCountStat`s, and a daily
  `CountStat` for feeds per realm (FR-056).
- **Organization export**: `zerver_channelfeed`, `zerver_channelfeeditem`,
  `zerver_channelfeedcredential` and `zerver_userfeedlinksecret` are
  added to `NON_EXPORTED_TABLES` in `zerver/lib/export.py`. Credentials
  and link secrets must never be exported (FR-026, FR-039); the feed and
  item tables are excluded in this release because the credential key is
  per server and OPML is the supported way to move feeds. Exporting feed
  definitions with the organization is a possible follow-up.
- **Feed limit**: `settings.MAX_CHANNEL_FEEDS_PER_REALM = 500`, checked
  under a realm row lock when creating or importing (FR-058).
- **Naming**: the web app already uses "channel feed" for the
  all-messages view of a channel ("Go to channel feed" in
  `left_sidebar_stream_actions_popover.hbs`). To avoid two meanings, UI
  strings for this feature say "Add a feed", "Feeds in this channel",
  "Copy feed link" and the settings section is "Channel feeds" as the
  spec requires; code identifiers use `channel_feed` for incoming feeds
  and `feed_link` for outgoing ones. **Open product question** recorded
  in the plan: whether the settings section name should change.

## R21. Testing approach

- **Decision**: Backend tests in `zerver/tests/test_channel_feeds.py`,
  `test_channel_feed_fetch.py`, `test_feed_links.py` and additions to
  `test_events.py`, `test_openapi.py`-driven docs tests, `test_import_export.py`
  and `test_rate_limiter.py`-style tests; outbound HTTP is mocked with
  the `responses` library as elsewhere; feed documents live in
  `zerver/tests/fixtures/channel_feeds/`. Frontend unit tests in
  `web/tests/`; UI checked with the visual-test skill and the
  `.claude/rules/ui-testing.md` checklist. Security requirements each get
  a negative test (wrong user, wrong signature, removed subscriber,
  cross-origin redirect with credentials, private address, non-admin
  company-network request, credential absence from every payload).
