# Phase 0 Research: Channel Feeds

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so every item below is a decision
made from reading the repository. Items marked **REVIEW** change or narrow
something the spec states and should be confirmed at design review.

Each entry: **Decision** / **Rationale** / **Alternatives considered**.
Symbol names (not line numbers) are cited so the references stay valid.

## R-01 Outbound fetching of ordinary (public) feeds

- **Decision**: Fetch through `zerver.lib.outgoing_http.OutgoingSession`
  (role `"channel_feed"`), which sends every request through the Smokescreen
  proxy in production. Redirects are followed by our own loop
  (`allow_redirects=False`, at most 5 hops), so each hop is re-validated and
  goes through the proxy again. The body is read with `stream=True` and
  counted after content decoding, stopping at 2 MB; a wall-clock deadline of
  10 seconds covers the whole fetch including redirects (the adapter timeout
  alone is per socket operation).
  When no proxy is in effect (the development environment, or a production
  server whose `http_proxy` host is configured empty), the fetcher uses the
  in-process address policy of R-02 in "public addresses only" mode, so the
  feature is never an unfiltered request primitive.
- **Rationale**: FR-011 asks for the same protection as outgoing webhooks and
  link previews, which is `OutgoingSession`. Unlike those, a feed preview
  returns up to 2,000 characters of the response body to an ordinary member,
  so it must not silently degrade to unfiltered access where the proxy is
  absent. A proxy refusal (Smokescreen's denial response) is mapped to the
  distinct error code `unreachable_from_internet`, which is what lets the UI
  offer the company-network option to administrators.
- **Alternatives considered**: `requests` redirect handling (cannot apply the
  per-hop credential and address rules of FR-027/FR-031); relying on the proxy
  only (leaves dev and proxy-less servers open).

## R-02 Company-network fetching

- **Decision**: Marked feeds bypass Smokescreen (it denies private ranges)
  and use a dedicated `requests` adapter in `zerver/lib/channel_feeds/fetch.py`
  whose connections resolve the hostname once, check **every** resolved
  address against the policy, and connect to the checked address itself
  (hostname kept for `Host` and TLS verification). This closes the DNS
  rebinding gap between "check" and "connect". `trust_env` is off so
  environment proxies cannot reroute it.
  Policy for company-network mode, applied at every redirect hop, on the
  normalized address (IPv4-mapped IPv6 unwrapped):
  - always denied: loopback, unspecified, link-local (`169.254.0.0/16`,
    `fe80::/10`, which includes the common metadata addresses),
    `fd00:ec2::254`, multicast, and every address the Zulip server itself
    answers on (addresses of local interfaces, and what `EXTERNAL_HOST` and
    realm hosts resolve to);
  - if the operator set `CHANNEL_FEEDS_COMPANY_NETWORK_RANGES`, the address
    must be inside one of them; public addresses remain allowed so an
    intranet feed may redirect to a public CDN.
  Server settings (in `zproject/default_settings.py`, documented in
  `docs/production/settings.md`): `CHANNEL_FEEDS_ENABLED = True`,
  `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK = False`,
  `CHANNEL_FEEDS_COMPANY_NETWORK_RANGES: list[str] = []`. The effective
  "allowed" value is forced to false when `settings.CORPORATE_ENABLED`
  (Zulip Cloud), and is checked at preview, save, edit **and** fetch time, so
  turning the switch off stops existing marked feeds (they fail with a notice
  rather than falling back to another route).
- **Rationale**: FR-028 to FR-031, A-03. Multi-host installs have internal
  services (database, cache, queue) on non-local addresses that the server
  cannot infer; the ranges setting is how the operator fences those off, and
  the documentation must say so.
- **Alternatives considered**: adding Smokescreen allow-ranges (server-wide,
  would also open outgoing webhooks and link previews to the intranet, and
  per-feed marking would mean nothing); checking the hostname before the
  request and then connecting normally (rebinding).

## R-03 Feed parsing

- **Decision**: Parse RSS 0.9x/2.0 and Atom 1.0 with `defusedxml` (already a
  dependency; DTDs, entities and external references forbidden) and JSON Feed
  with `json`, in `zerver/lib/channel_feeds/parse.py`, producing one
  `ParsedFeed`/`ParsedItem` dataclass shape. Item identity: `guid`/`id`, else
  link, else title+date, else the item is skipped; the stored key is a SHA-256
  of that identity. No new dependency.
- **Rationale**: Only a handful of fields are needed, the parser runs on
  hostile input, and `defusedxml` is the repository's existing answer for
  untrusted XML. Dates use `email.utils.parsedate_to_datetime` and ISO 8601
  parsing.
- **Alternatives considered**: `feedparser` (what the `rss` script in
  python-zulip-api uses): more tolerant of malformed feeds, but a new
  dependency with its own HTML sanitizer and no JSON Feed in released
  versions. Risk accepted: some malformed real-world feeds will fail to
  parse; the failure text shown in preview makes that diagnosable.

## R-04 Turning items into messages (untrusted content)

- **Decision**: Summary HTML is converted with the existing
  `zerver.lib.markdown.from_html.ZulipMarkdownConverter` (already drops
  unsafe link schemes through `sanitize_url`), truncated to 1,000 characters.
  Title links and item links are emitted only for `http`/`https`. Mentions
  are prevented in two independent layers:
  1. the formatter neutralizes mention syntax in all feed-derived text
     (user, silent, group, and wildcard forms), verified by Markdown tests
     for each form;
  2. feed messages are sent through a new keyword-only option on
     `internal_prep_stream_message` that renders with mention processing
     off, and the worker asserts the prepared message has no mentioned
     users, groups or wildcard before sending.
  Response excerpts (preview and failure notice) are wrapped in a code block
  whose fence comes from `fenced_code.get_unused_fence`; in the preview API
  they are a plain JSON string that the web app inserts as text.
  Topic names from `{feed}`/`{author}` have control characters removed, a
  leading `RESOLVED_TOPIC_PREFIX` stripped, and are cut with
  `truncate_topic`.
- **Rationale**: FR-015, A-13. One layer of string escaping is the kind of
  check that silently stops working when Markdown syntax grows; the send-side
  switch makes the property structural. It touches the message-send path, so
  it is its own small prep commit with tests.
- **Alternatives considered**: escaping only; sending as a code block
  (loses formatting required by FR-014).

## R-05 The Feed Bot — **REVIEW (FR-004)**

- **Decision**: A cross-realm system bot like Notification Bot: `FEED_BOT`
  in `zproject/default_settings.py`, an `INTERNAL_BOTS` entry and membership
  in `CROSS_REALM_BOT_EMAILS` in `zproject/computed_settings.py`, created by
  `create_internal_realm` on new servers and by a data migration on existing
  ones. It posts with `internal_send_stream_message`, which needs no
  subscription and is independent of the channel's posting rules.
  **The Feed Bot is not subscribed to private channels.**
- **Rationale**: FR-013 requires one organization-independent sender.
  `bulk_add_subscriptions` asserts that every subscribed user belongs to the
  channel's realm, so FR-004 cannot be met for a cross-realm bot without
  breaking that invariant. Doing so would also give one server-wide account
  message rows for private channels in every organization, which is a
  confidentiality cost with no functional benefit: delivery into private
  channels (the intent of FR-004) works without it.
- **Alternatives considered**: a per-realm bot through `REALM_INTERNAL_BOTS`
  (can be subscribed, but contradicts FR-013 and adds a bot account, visible
  in the user list, to every organization); relaxing the realm assertion.
  If design review insists on a visible subscriber, the per-realm bot is the
  only sound route.

## R-06 Scheduling and running fetches

- **Decision**: A supervisor-run management command `fetch_channel_feeds`
  (same shape as `deliver_scheduled_messages`, added to
  `zulip-once.conf.template.erb`, `tools/run-dev`, `scripts/restart-server`
  and `scripts/stop-server`) claims due feeds each cycle
  (`next_fetch_time <= now`, not paused, realm active, `SELECT … FOR UPDATE
  SKIP LOCKED`, advancing `next_fetch_time` before releasing) and enqueues
  feed IDs on a new `channel_feeds` queue. A queue worker
  (`zerver/worker/channel_feeds.py`) fetches, records items and posts.
  The worker locks the feed row, inserts `ChannelFeedItem` rows
  (unique on feed + item key) and sends the messages for the rows it actually
  inserted in the same transaction.
- **Rationale**: 500 feeds × up to 10 s each cannot run serially in one loop
  (SC-002, SC-008); the queue gives concurrency and isolation from web
  requests. Record-and-send in one transaction means a crash can lose an item
  but never post one twice (SC-003).
- **Alternatives considered**: a cron job per minute (coarser, another
  mechanism to deploy); fetching inside the scheduler loop.

## R-07 Credentials

- **Decision**: Key `channel_feeds_credentials_key` in `zulip-secrets.conf`,
  generated by `scripts/setup/generate_secrets.py`. Secrets live only in a
  separate table `ChannelFeedCredential` (one-to-one with the feed),
  encrypted with AES-GCM from `cryptography` (already used in
  `zerver/views/auth.py`), with the realm ID, feed ID and the origin
  (`scheme://host:port`) the credentials were entered for as associated
  data. The fetcher attaches credentials only to a hop whose origin equals
  that origin, so decryption itself fails for any other host. The table is in
  `NON_EXPORTED_TABLES`; no serializer, event or log formatter ever receives
  the row. Header names are validated against a deny-list (`Host`,
  `Content-Length`, `Transfer-Encoding`, `Connection`, `Proxy-*`, …) and for
  header-injection characters.
  Missing or changed key: adding authenticated feeds is refused; existing
  ones fail with the generic error code `credentials_unavailable`.
- **Rationale**: FR-024 to FR-027, A-05, A-07. A separate table makes
  "write-only" a property of the schema rather than of every serializer, and
  keeps secrets out of the organization export without field-level scrubbing.
- **Alternatives considered**: columns on `ChannelFeed` (every `values()`
  call and the exporter would need to remember to omit them); Fernet (no
  associated data, so host binding would be a convention).

## R-08 Feed links: address, signature, secret

- **Decision**: `GET /feed/<view path>.(atom|json)` is a plain Django view
  (not under `/json` or `/api`) with no session requirement. The view path is
  parsed with the same decoder as narrow URLs (`parse_narrow_url` is split so
  its term loop can take a path). Channel operands must carry an ID; DM
  operands are user-ID slugs. The signature is
  `base64url(HMAC-SHA256(secret, "v1:" realm_id ":" user_id ":" canonical))`,
  where `canonical` is the JSON of the parsed terms with operands reduced to
  IDs — so the decorative slug (`42-ward-7`) is not signed and re-encoding by
  feed readers does not break links, while user, realm and view are bound.
  The format suffix is not signed, so `.atom` ↔ `.json` works.
  The per-user secret is a row in a new table `FeedLinkSecret` (random,
  created on first use, replaced by reset), never serialized, in
  `NON_EXPORTED_TABLES`. Links are minted only by `POST /json/feed_links`.
- **Rationale**: FR-034, FR-035, FR-042. A separate table keeps the secret
  out of `UserProfile` serialization, caches and the data export.
- **Alternatives considered**: signing the literal path (breaks on harmless
  re-encoding); a secret column on `UserProfile`; reusing the API key (would
  put an API credential in feed readers).

## R-09 Feed links: what a request may see

- **Decision**: Order of checks on **every** request, before any cache
  lookup: IP rate limit → realm from host, active, feature enabled → user by
  ID in that realm and active → constant-time signature check (a dummy secret
  is used when the user does not exist, so timing and response are the same)
  → per-user rate limit → parse and validate the narrow. Any failure up to
  here returns one fixed 404 response.
  Content comes from the same code as `GET /messages`: `fetch_messages` with
  the link's user (`num_before=50`, newest anchor), then
  `bulk_access_messages` as a second gate, then `messages_for_ids`.
  `get_base_query_for_search` already excludes leftover `UserMessage` rows in
  channels the user lost, and `access_narrow` returns nothing for a channel
  the user cannot access. When the user cannot access the narrowed channel,
  the conversation does not exist, or the narrow is invalid for them, the
  answer is a valid feed with a generic title and no entries — identical in
  all those cases. Channel and topic names appear in titles only after the
  access check passed. Uploaded-file links are made absolute and nothing
  else: no temporary or signed file URLs.
  Web-public links (no `u`, no `sig`): served only if
  `realm.allow_web_public_streams_access()`, the narrow passes
  `is_spectator_compatible`, and the channel is currently web-public;
  content via `fetch_messages(user_profile=None, is_web_public_query=True)`.
  A request that carries `u` or `sig` is never treated as a public request.
- **Rationale**: FR-036, FR-037, FR-040, A-01. Reusing the message-fetch path
  keeps one source of truth for message access (history visibility, guests,
  DM participation, plan message-history limits).
- **Alternatives considered**: a feed-specific query (a second copy of the
  access rules).

## R-10 Feed links: reuse of responses — **REVIEW (SC-008 wording)**

- **Decision**: A built response (body, ETag, last-modified) is stored in the
  Django cache for 300 seconds in exactly two classes:
  - `shared-channel`: the narrow is exactly a channel, or a channel and
    topic; reused only for a request whose user is, at that moment, a
    non-guest with content access and full history access to that channel
    (`can_access_stream_history`). Everyone in that class sees identical
    content.
  - `web-public`: keyed separately, reused only after the web-public checks
    of R-09 pass.
  Every other view (mentions, starred, DMs, searches, channels with protected
  history, guests) is rebuilt on each request and never stored. All requests
  get `ETag`/`If-None-Match` handling, so polling readers still receive
  `304`. Personal responses carry `Cache-Control: private, no-cache`; public
  ones `no-cache` (revalidate), so no intermediary can keep serving a view
  after access ends. Also sent: `Referrer-Policy: no-referrer`,
  `X-Content-Type-Options: nosniff`.
- **Rationale**: FR-041, A-02. A per-user stored copy of a multi-channel view
  could contain a message from a channel the user lost a minute ago, and
  "loss of access takes effect on the next request" rules that out. The load
  target (many readers of one public channel) is met by the shared class;
  single-reader views cost one 50-message fetch and are rate limited. The
  "90% without rebuilding" measure in SC-008 is therefore read as applying to
  the many-readers channel case.
- **Alternatives considered**: keying on path and format as the PRD sketched
  (delivers one user's mentions to another); per-user caching with
  invalidation on every access change (many invalidation sites, each a
  potential leak).

## R-11 Logging of feed-link parameters

- **Decision**: Django's request log (`write_log_line`) already records
  `request.path` without the query string. Add an nginx `location /feed/`
  in `puppet/zulip/files/nginx/zulip-include-frontend/app` using a log format
  that records `$uri` instead of the full request line, scrub `sig` in the
  Sentry request data, and log the requester as `feed-link:<user id>`.
  Analytics counts requests only.
- **Rationale**: FR-043.

## R-12 Rate limiting

- **Decision**: New domains in `DEFAULT_RATE_LIMITING_RULES`, used through
  `rate_limit_request_by_ip` / `rate_limit_user`:
  `feed_link_by_ip` (60 per minute), `feed_link_by_user` (120 per minute),
  `channel_feed_preview_by_user` (10 per minute),
  `channel_feed_create_by_user` (30 per hour). Operators tune them with the
  existing `RATE_LIMITING_RULES` override.
- **Rationale**: FR-008, FR-043; initial values per the spec's assumptions.

## R-13 Permissions

- **Decision**:
  - `Realm.can_add_channel_feeds_group` in `REALM_PERMISSION_GROUP_SETTINGS`
    (default `SystemGroups.MEMBERS`, `allow_everyone_group=False`,
    `allow_nobody_group=True`); creation additionally requires a non-guest.
  - "Allowed to post in the channel" reuses `access_stream_for_send_message`
    for the acting user (FR-003), for add, move and import.
  - Maintainer = active creator, or realm administrator/owner, or non-guest
    with an active subscription to the feed's channel; every maintainer must
    also have access to the channel (`access_stream_by_id`).
  - One function, `check_channel_feed_update_allowed`, takes the set of
    changed fields and is the only place that decides edits, used by the
    endpoint and by import, so the UI and API cannot diverge.
  - Listing and events use `can_access_stream_metadata_user_ids` /
    `user_has_metadata_access`.
  - Plan (FR-053): creation, resume and import call
    `realm.ensure_not_on_limited_plan()`; feed links are not plan-gated.
- **Rationale**: FR-002, FR-019, FR-020, FR-022, A-09 to A-11; dependencies
  section of the spec ("reused as the single source of truth").

## R-14 API shape, events and address visibility

- **Decision**: REST endpoints per [contracts/rest-api.md](./contracts/rest-api.md);
  `channel_feed` events (`add`/`update`/`remove`) and a `channel_feeds` list
  in `POST /register` per [contracts/events.md](./contracts/events.md).
  Register data and events carry `url_host` only and never the full address,
  so one payload is correct for every recipient. The full address is
  returned only by `GET /channel_feeds/{id}` to the creator and
  administrators. When a user gains access to a channel, the feeds of that
  channel are sent next to the existing channel-creation event
  (`send_stream_creation_events_for_previously_inaccessible_streams`); when
  they lose it, clients and `apply_event` drop that channel's feeds on the
  channel `delete` event. An `update` event is sent when the fetch status
  changes, not on every poll.
- **Rationale**: FR-022, FR-023, FR-050. Per-recipient payload variants are a
  known source of leaks on role changes; removing the variant removes the
  problem. One API feature level bump with changelog entries, per
  `.claude/rules/api-changelog.md`.

## R-15 Audit log and usage measures

- **Decision**: New `AuditLogType` values `CHANNEL_FEED_CREATED = 950`,
  `CHANNEL_FEED_UPDATED = 951`, `CHANNEL_FEED_DELETED = 952`,
  `CHANNEL_FEED_COMPANY_NETWORK_CHANGED = 953`,
  `USER_FEED_LINKS_RESET = 960` (range unused today). `extra_data` for
  updates holds field names only. Usage: `LoggingCountStat`s in
  `analytics/lib/counts.py` — `channel_feed_items_posted::day`,
  `channel_feed_fetch_failures:cause:day` (subgroup = error code),
  `feed_link_requests:reuse:day` (subgroup = `reused`/`built`); feeds per
  organization is read from the table.
- **Rationale**: FR-051, FR-052.

## R-16 Organization export/import and OPML

- **Decision**: `ChannelFeed` and `ChannelFeedItem` are exported with the
  realm (`zerver/lib/export.py`, `import_realm.py`, with ID remapping for
  channel, creator and message); on import, feeds whose authentication type
  is not none arrive paused with `needs_credentials`, and the company-network
  mark is cleared. OPML: export built with `xml.etree.ElementTree`
  (attributes `text`, `xmlUrl`, `type="rss"`, plus `zulip:*` attributes for
  channel, topic, interval, auth type and header name); import parsed with
  `defusedxml` (DTD and entities forbidden), after a 1 MB size check, at
  most 500 `outline` entries with `xmlUrl`; all entries are validated first
  and created in one transaction, so a bad file creates nothing. Imported
  feeds do not run a network fetch during the request; their first fetch
  applies the "three newest" rule.
- **Rationale**: FR-044 to FR-047, FR-024, A-06.

## R-17 Failure handling

- **Decision**: Error codes (`timeout`, `too_large`, `http_error`,
  `not_a_feed`, `unreachable_from_internet`, `blocked_address`,
  `too_many_redirects`, `moved_with_credentials`, `credentials_unavailable`,
  `connection_error`) are stored on the feed with the HTTP status. The body
  excerpt is used only to compose the notice and is not stored. At the third
  consecutive failure the Feed Bot posts one notice (host only, error, first
  500 characters in a fence) and its message ID is stored; after 7 days of
  continuous failure the feed is paused (`paused_reason=failures`) and that
  message is edited with `do_update_message`. Success resets the counters.
  Excerpts and error strings pass through a redaction step that removes the
  feed's credential values in case a server echoes them back.
- **Rationale**: FR-017, FR-018.

## R-18 Web app placement — **REVIEW (UX)**

- **Decision**: Data module `web/src/channel_feeds.ts`; add/edit/preview
  modal `channel_feeds_ui.ts`; a **Feeds** panel in channel settings; an
  organization section `settings_channel_feeds.ts` (list, group setting,
  OPML); `feed_links.ts` for **Copy feed link**, wired into the existing
  channel, topic and left-sidebar view popovers; a **Feeds** block in
  personal settings for **Reset my feed links**.
  Open point: DM conversations and search results have no "⋮" view menu
  today. Recommended: add the item to the DM row popover in the left sidebar
  and to the message view header for search/DM views. This adds UI in new
  places and needs a design decision before that task is implemented.
- **Rationale**: FR-033, FR-048; AGENTS.md forbids silent UX decisions.

## R-19 Constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled
  template, so it defines no gates. The plan's Constitution Check uses the
  repository's `AGENTS.md` and `.claude/rules/` as the governing rules.
- **Alternatives considered**: running `/speckit-constitution` (a separate
  step, out of scope here).

## Remaining unknowns

None block planning. Items for design review: R-05 (FR-004), R-10 (SC-008
reading), R-18 (menu placement), and the spec's own A-01 to A-13.
