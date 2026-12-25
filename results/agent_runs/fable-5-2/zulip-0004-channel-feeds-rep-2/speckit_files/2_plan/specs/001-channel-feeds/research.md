# Phase 0 Research: Channel Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Each entry records a decision, why it was made, and what else was considered.
Statements about the existing codebase name the file or symbol they were read
from. Items marked **Unverified** were not confirmed in the code and must be
checked when the corresponding task is implemented.

Nobody was available to answer questions during planning. Decisions that a
product or engineering lead should confirm are collected in
[Decisions needing confirmation](#decisions-needing-confirmation).

## R-1. Feed Bot identity and how it posts

- **Decision**: Add a system bot `FEED_BOT` (`feed-bot@zulip.com`, "Feed Bot")
  to `INTERNAL_BOTS` and `CROSS_REALM_BOT_EMAILS` in
  `zproject/computed_settings.py`, with the default address in
  `zproject/default_settings.py`. It lives in the system bot realm and is
  fetched with `get_system_bot(settings.FEED_BOT, realm.id)`. Messages are
  sent with `internal_send_stream_message`.
- **Rationale**: This is how Notification Bot works. It gives one sender that
  is the same in every organization and belongs to no person (FR-021). In
  `zerver/lib/streams.py`, both `check_stream_access_based_on_can_send_message_group`
  and `access_stream_for_send_message` return early for
  `is_cross_realm_bot_email(sender.delivery_email)`, so the bot can post to a
  private channel without being subscribed and without anyone gaining access
  (FR-005), and it is not subject to a channel's posting group.
- **Consequence**: Because the bot bypasses every channel posting rule, the
  feed permission checks in R-9 are the only thing that stops a user from
  posting through it. They must be enforced in one shared function used by
  create, update, move and import.
- **Alternatives considered**: A per-organization bot user (needs an owner or
  ownerless bot rows in every realm, counts against bot listings, and would
  have to be subscribed to private channels). Posting as Notification Bot
  (cannot be told apart from system notices, and the spec names a Feed Bot).
- **Unverified**: How existing servers get a new system bot on upgrade.
  `zerver/lib/server_initialization.py` (`create_internal_realm`) creates
  them for new installs; a data migration is the expected route for existing
  ones. Also confirm that the internal-realm bot shows correctly in
  `cross_realm_bots` in the `/register` response.

## R-2. Outbound fetching and destination rules

Existing behaviour: `zerver/lib/outgoing_http.py` `OutgoingSession` sends
every outgoing request through the Smokescreen proxy in production and sets a
timeout. `docs/production/deployment.md` states that Smokescreen "denies
access to all non-public IP addresses, including 127.0.0.1" by default, that
operators can widen it with `[http_proxy] allow_addresses`/`allow_ranges`, and
that the proxy can be disabled with an empty `host`. In development
(`settings.DEVELOPMENT`) no proxy is used. Smokescreen rules apply to all
outgoing requests alike; there is no per-request rule.

- **Decision**: One fetch function, `zerver/lib/channel_feeds/fetch.py`
  `fetch_feed_url`, used by scheduled fetches and by preview (FR-006), with
  two transports:
  1. **Public feeds, proxy configured**: `OutgoingSession(role="channel_feed")`
     through Smokescreen, the same as every other user-triggered request
     (FR-022). Smokescreen decides on the address it connects to.
  2. **Company-network feeds, or no proxy configured**: a direct connection
     through a new `requests` adapter that resolves the host, checks every
     resolved address against the policy below, and connects to the checked
     address (not to the name again), so the decision is made on the address
     actually connected to (FR-036).
- **Destination policy** (in `zerver/lib/channel_feeds/destination.py`):
  - *Always refused, for every feed*: loopback (`127.0.0.0/8`, `::1`),
    link-local (`169.254.0.0/16`, which contains the usual cloud metadata
    address, and `fe80::/10`), the IPv6 metadata address `fd00:ec2::254`,
    unspecified and multicast addresses, IPv4-mapped IPv6 forms of any of
    these, addresses bound to the server's own interfaces, and host names
    equal to `EXTERNAL_HOST` or any realm host.
  - *Public feeds on the direct transport*: additionally only globally
    routable addresses.
  - *Company-network feeds*: private addresses allowed, restricted to
    `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES` when the operator has set
    it (FR-035).
- **Redirects**: `allow_redirects=False`; the function follows up to 5
  redirects itself so that the full policy runs on every hop (FR-012).
  Credentials are dropped when the next hop's scheme, host or port differs
  (FR-031). A company-network feed does not follow a redirect to another host
  (FR-037). Only `http` and `https` targets are followed.
- **Limits**: `stream=True`; the body is read in chunks against one overall
  10-second deadline (not only a per-read timeout) and abandoned once the
  decompressed size passes 2 MB (FR-017).
- **Rationale**: Reuses the server's existing protection where it exists, and
  adds an in-process check only where Smokescreen cannot make the distinction
  (it cannot tell a company-network feed from any other request) or is absent.
- **Residual risk, recorded**: On transport 1 the always-refused list is
  enforced by Smokescreen's defaults. An operator who has added loopback or
  link-local addresses to Smokescreen's allow list has opened them to all
  outgoing requests, feeds included. The fetch function also refuses a URL
  whose host is a literal always-refused address or resolves to one before
  sending, which is not proof against DNS rebinding on that transport. The
  operator documentation will say this.
- **Alternatives considered**: Smokescreen roles with per-role rules
  (Smokescreen is started with command-line ACL flags in
  `puppet/zulip/templates/supervisor/smokescreen.conf.erb`; there is no role
  configuration to extend). Telling operators to add internal hosts to
  `allow_addresses` (opens those hosts to every user's link previews and
  outgoing webhooks, which is the problem D-1 in the spec exists to avoid).
  Always connecting directly (breaks deployments whose only egress is the
  proxy).
- **Unverified**: The exact urllib3 hook for connecting to a pre-checked
  address while keeping the `Host` header and TLS server name. This needs a
  short prototype with tests for IPv4, IPv6, multiple A records and a name
  whose answers change between lookups.

## R-3. Feed parsing

- **Decision**: Write a small parser in `zerver/lib/channel_feeds/parse.py`
  for RSS 0.9x/2.0 and Atom 1.0 on `defusedxml.ElementTree`, and for JSON Feed
  1.0/1.1 on `orjson`. No new dependency.
- **Rationale**: `defusedxml` is already a dependency (`pyproject.toml`; used
  in `zerver/views/video_calls.py`) and refuses entity expansion and external
  entities, which covers the "self-expanding" and "external resources" cases
  (FR-017, edge cases). The three formats need only title, link, id, author,
  date and summary. The parser adds a nesting-depth limit and an element-count
  limit on top of the 2 MB cap. The same module parses OPML (FR-060).
- **Alternatives considered**: `feedparser` (not currently a dependency; adds
  a provision bump; is lenient in ways that are hard to reason about for
  hostile input; and its entry point will fetch a URL if handed one, which
  must never happen here). `lxml` (a dependency, but needs careful parser
  flags to be safe; `defusedxml` is safe by default).
- **Item identity** (FR-002, edge cases): `guid`/`id`, else link, else title
  plus date. Stored as a SHA-256 of a kind prefix and the value, so identity
  is fixed-length and independent of the feed's address.

## R-4. Turning a feed item into a message

- **Decision**: `zerver/lib/channel_feeds/render.py` builds message content
  as in PRD Appendix B: bold linked title, author and date line, summary
  truncated at 1,000 characters (FR-014). HTML summaries are converted with
  the existing `ZulipMarkdownConverter` in
  `zerver/lib/markdown/from_html.py` (which already drops unsafe link schemes
  through `sanitize_url`).
- **Untrusted text** (FR-015): no flag was found that turns off mentions for
  a message (`email_gateway` in `zerver/lib/markdown/__init__.py` only
  disables the code block processor). So:
  1. Every piece of feed text (title, author, summary, feed title) passes
     through one escaping function that neutralises Zulip syntax: `@`
     mentions, `#` channel links, widget commands, fences and link syntax.
  2. Links are emitted only for `http`/`https` URLs.
  3. Before sending, the prepared message's rendering result is checked. If
     it reports any user, group or wildcard mention, or widget content, the
     item is re-sent as fully escaped plain text. This second check is what
     the tests assert on, so a gap in the escaping cannot notify anyone.
- **Topic** (edge case "Topic template output"): substitute `{feed}` and
  `{author}`, strip characters not allowed in topics and the resolved-topic
  prefix, truncate to the maximum topic length, and fall back to the feed's
  name when empty.
- **Alternatives considered**: Adding a "no mentions" parameter to the
  message send path (touches the core send path used by everything; could be
  a later improvement, and would be opened as its own change). Posting the
  summary in a code block (unreadable, and the PRD specifies formatted
  summaries).

## R-5. Scheduling and running fetches

- **Decision**: A management command `enqueue_channel_feed_fetches`, run as a
  long-lived supervisor program in the same way as
  `deliver_scheduled_messages`
  (`puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`), wakes
  once a minute, selects feeds with `next_fetch_at <= now` and not paused
  using `select_for_update(skip_locked=True)`, advances `next_fetch_at`, and
  puts one event per feed on a new `channel_feed_fetches` queue. A new
  `QueueProcessingWorker` in `zerver/worker/channel_feed_fetches.py` does the
  fetch, parse, post and state update.
- **Rationale**: Matches existing patterns (scheduler program plus queue
  worker). Advancing `next_fetch_at` in the same transaction as the selection
  prevents two fetches of one feed. Network time stays out of web requests.
- **Scale** (SC-002, SC-011): 500 feeds at 15 minutes is about 0.6 fetches
  per second for one organization. One worker handling slow feeds serially
  could fall behind, so the queue is shardable in the way
  `MOBILE_NOTIFICATIONS_SHARDS` and `USER_ACTIVITY_SHARDS` already are
  (`zproject/computed_settings.py`), default 1. Feeds are spread across the
  interval by a per-feed offset so they do not all fall due together.
- **Server switch** (FR-062): when `CHANNEL_FEEDS_ENABLED` is false the
  command enqueues nothing and the worker discards events.
- **Alternatives considered**: Fetching inside the scheduler loop (one slow
  host delays every feed). A cron job per interval (no existing per-minute
  cron pattern; coarser).
- **Preview** (FR-006): runs the same fetch function synchronously in the web
  request, rate-limited per user (R-11). Recorded trade-off: a preview can
  hold a web worker for up to 10 seconds. Moving preview to a queue with
  polling is the fallback if this proves a problem in beta.

## R-6. Never posting an item twice

- **Decision**: `ChannelFeedItem` has a unique constraint on
  `(feed, item_key)`. The worker inserts the row first, then sends the
  message, then stores the message ID on the row. A crash in between leaves
  an item recorded and not posted.
- **Rationale**: SC-003 requires zero duplicates. At-most-once delivery
  guarantees that; the cost is that a crash at exactly the wrong moment can
  drop one item, which is the acceptable side of the trade.
- **First fetch** (FR-008): a feed starts with `initialized = False`. Its
  first successful fetch posts the three newest items and records all others
  as seen without posting. Imported feeds use the same path (FR-060).
- **Burst** (FR-016): at most 10 item messages, then one "and N more"
  message; the N are recorded as seen.
- **Edits** (FR-027): changing address or channel keeps the feed row and its
  items, so identity survives.

## R-7. Feed health

- **Decision**: The feed row carries `consecutive_failures`,
  `first_failure_at`, `last_fetch_status` (an enumerated cause plus HTTP
  status), and `failure_notice_message_id`. On the third consecutive failure
  the Feed Bot posts one notice and its ID is stored. When
  `now - first_failure_at >= 7 days` on a failure, the feed is paused and the
  notice is edited with `do_update_message`. A success clears the counters
  and the notice ID, so a later run of failures posts a new notice (FR-018).
- **Notice content** (FR-019): status or error class only, plus a body
  excerpt of at most 500 characters in a code block only when the feed has no
  authentication and is not a company-network feed. Never the address beyond
  the host (FR-033).
- **Bot cannot post**: counted as a failure with its own cause; no notice is
  attempted; the status is visible in the administrators' list.
- **Channel archived**: `do_deactivate_stream` in `zerver/actions/streams.py`
  pauses the channel's feeds with a pause reason; unarchiving does not resume
  them.

## R-8. Feed credentials

- **Decision**: A new secret `channel_feed_credentials_key` in
  `zulip-secrets.conf`, generated by `scripts/setup/generate_secrets.py`
  (FR-063) and read in `zproject/computed_settings.py`. Credentials are
  serialised to JSON and encrypted with Fernet from `cryptography` (already a
  dependency) into one binary column. Only `auth_type` is ever serialised to
  clients, events, audit records or exports (FR-029).
- **Rationale**: Fernet is authenticated encryption with a simple key format
  that `generate_secrets.py` can produce. Username, password, header name and
  header value all go inside the ciphertext, so no part of them sits in a
  plain column. A missing key makes saving a feed with authentication fail
  with an explanation (FR-030); a failed decryption sets the fetch status to
  "credentials unavailable" (edge case "Credentials key lost or changed").
- **Header validation** (FR-009): header names must be valid tokens and are
  refused if they are in a deny list (`Host`, `Content-Length`,
  `Transfer-Encoding`, `Connection`, `Proxy-*`, `Upgrade`, `TE`, `Trailer`,
  `Cookie`, and similar hop-by-hop or framing headers). Names and values
  containing CR or LF are refused.
- **Logging**: credentials are attached to the request at the last moment and
  the fetch function logs host and cause only.
- **Alternatives considered**: `AESGCM` as used in `zerver/views/auth.py`
  (works, but needs nonce handling written by hand). PyNaCl `SecretBox` (also
  a dependency; equivalent; Fernet chosen for the simpler key format).
  Deriving the key from `SECRET_KEY` (the spec asks for a dedicated key).

## R-9. Who may do what to a feed

- **Decision**: All checks live in `zerver/lib/channel_feeds/access.py` and
  are called by every view and by import:
  - *Add / change address, channel or authentication*: user is in
    `realm.can_add_channel_feeds_group` (FR-001, FR-025), can access the
    channel's content (`user_has_content_access` in `zerver/lib/streams.py`)
    and passes `access_stream_for_send_message` for it (FR-004).
  - *Pause, resume, rename, topic, interval, delete*: administrator or owner;
    or non-guest, subscribed, and allowed to send (FR-024).
  - *View*: can access the channel's content (FR-023).
  - *Company-network mark or address of a marked feed*: owner or
    administrator, and company-network feeds are available (R-10) (FR-034,
    FR-037, FR-038).
  - *Full address*: creator, owners and administrators; others get the host
    (FR-033).
- **Setting**: `Realm.can_add_channel_feeds_group`, a group permission
  setting declared like `can_create_bots_group` in `zerver/models/realms.py`
  (`allow_nobody_group=True`, `allow_everyone_group=False`, default
  `SystemGroups.MEMBERS`), which gives "defaults to Members, cannot include
  guests" (FR-061).
- **Plan** (FR-064): feeds can be added when `realm.plan_type` is
  `PLAN_TYPE_SELF_HOSTED`, `PLAN_TYPE_STANDARD`, `PLAN_TYPE_STANDARD_FREE` or
  `PLAN_TYPE_PLUS`, and not on `PLAN_TYPE_LIMITED`. Treating sponsored
  Standard (`STANDARD_FREE`) as Standard is a planning decision.
- **Limit** (FR-010): `settings.MAX_CHANNEL_FEEDS_PER_REALM`, default 500.

## R-10. Company-network feeds

- **Decision**: Server settings `CHANNEL_FEEDS_COMPANY_NETWORK_ENABLED`
  (default `False`) and `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES`
  (default empty, meaning any private range not in the always-refused list).
  Company-network feeds are available to a realm only when the setting is on
  **and** `realm.plan_type == Realm.PLAN_TYPE_SELF_HOSTED`.
- **Rationale**: Cloud organizations never have the self-hosted plan type, so
  the feature stays unavailable to them even if the setting were turned on by
  mistake (FR-034). The mark is stored with the host it was approved for
  (`company_network_host`); a fetch of a marked feed refuses any other host,
  including by redirect (FR-037).
- **Alternatives considered**: `settings.CORPORATE_ENABLED` as the "is this
  Cloud" test (it is true in the development environment too, and describes
  the server, not the organization).

## R-11. Feed links: URL shape, signature and secret

- **Decision**:
  - URL: `/feed/<view path>.atom|.json?u=<user id>&sig=<signature>` on the
    realm's host, where the view path is the part of the app URL after
    `#narrow/` (FR-041). The app's hash encoding turns `.` into `.2E`
    (`zerver/lib/url_encoding.py` `encode_hash_component`), so the format
    suffix cannot be confused with the view. The path is parsed with the
    same logic as `parse_narrow_url` in `zerver/lib/url_decoding.py`.
  - The server canonicalises the parsed view (operator synonyms resolved,
    channel reduced to its ID, terms in a fixed order) and signs
    `version | realm id | user id | canonical view` with HMAC-SHA-256 keyed
    by the user's secret. The format suffix is not signed, so `.atom` and
    `.json` share a signature (acceptance scenario 3.12).
  - The secret is in a new table `UserFeedLinkSecret` (one row per user,
    created on first use), not a `UserProfile` column.
  - Links are made by `POST /json/feed_links` (R-14), which first checks that
    the user can open the view (FR-042).
- **Rationale**: `UserProfile` rows are cached, serialised into several API
  payloads and exported whole; a separate table listed in
  `NON_EXPORTED_TABLES` (`zerver/lib/export.py`) keeps the secret away from
  all of them (FR-042). One user and one view per signature gives FR-043.
  Reset replaces the row's secret, which invalidates every link at once
  (FR-047).
- **Surviving renames** (FR-046): channels are identified by ID in the path,
  so channel renames do not matter. For topics, the copied link includes the
  app's `with/<message id>` term; the server resolves it with
  `update_narrow_terms_containing_with_operator` in `zerver/lib/narrow.py`,
  as the app does, so the link follows the topic when it is moved or renamed.
- **Uniform refusal** (FR-043): unknown user, deactivated user, bot user,
  missing secret, wrong signature, deactivated realm, feature off (FR-062)
  and signed links turned off (FR-055) all return the same 404 with the same
  body. The HMAC is always computed (against a fixed dummy key when there is
  no secret) and compared with `constant_time_compare`.
- **Alternatives considered**: A stored token per link (needs a table of
  links and its own listing/revocation UI; the PRD specifies a signature).
  Signing with the user's API key (it is a credential with far wider powers,
  and it is returned to clients). A server-wide key (cannot be reset per
  user).

## R-12. Feed links: what is returned

- **Decision**: After the signature is accepted, the view builds the response
  with the same code path as `GET /messages`: `fetch_messages` in
  `zerver/lib/narrow.py` with `user_profile` set to the link's user,
  `is_web_public_query=False`, the newest anchor and `num_before=50`, then
  the same message serialisation the app's message API uses for that user.
  The shared part of `get_messages_backend`
  (`zerver/views/message_fetch.py`) is first extracted into a function, in a
  preparatory commit with no behaviour change, so that the feed view and the
  API cannot drift apart.
- **Rationale**: FR-044 and SC-006 require the feed to equal what the user
  can open in the app at request time, for every kind of view. Using the
  same function is the only way to make that true by construction, including
  for protected history, guests, direct messages and search.
- **No access** (FR-045): `fetch_messages` returns no rows when `access_narrow`
  refuses the channel. Any error raised after the signature check (unknown
  channel, bad operand) is also turned into a valid empty feed with status
  200, so the response does not reveal whether the view exists.
- **Public links** (FR-050): no `u`/`sig`. Requires
  `realm.allow_web_public_streams_access()`, a view of the form channel or
  channel plus topic, and runs `fetch_messages` with `user_profile=None`,
  `is_web_public_query=True` and the `channels:web-public` term added, as
  spectators' requests do. Anything else is the uniform 404. Checked on
  every request.
- **Content** (FR-048): rendered HTML content, sender full name, avatar URL,
  timestamp and `near` link. No email addresses. Uploaded-file links are left
  as ordinary Zulip URLs that require login; the feed view never rewrites or
  signs them. Relative URLs in rendered content are made absolute.
- **Formats**: Atom 1.0 generated with an XML writer (not string templates),
  and JSON Feed 1.1 with `orjson`.

## R-13. Feed links: stored copies

- **Decision**: On every request, after authentication, the server runs the
  access-checked message ID query. It then builds a fingerprint from the
  ordered message IDs and each message's last-edit time, and uses it for both
  the `ETag` and the cache key of the rendered document (memcached through
  `zerver/lib/cache.py`, 5-minute expiry). Signed copies are keyed by user,
  secret generation, canonical view and format; public copies by realm,
  canonical view and format.
- **Rationale**: FR-051 requires the access check before any stored copy is
  used, and SC-008 requires a removed user's very next request to contain
  nothing from the channel. Keying on the result of the access-checked query
  gives both: a stored copy is only reachable if the user can still see
  exactly those messages. Edits and deletions change the fingerprint, so they
  appear on the next request (FR-049 allows 5 minutes). The expensive part,
  rendering and serialising 50 messages, is what gets reused, which is what
  SC-012's "answered without re-rendering" measures. Per-user keys give D-9
  and SC-007. Cosmetic changes not in the fingerprint (a sender's new name)
  are bounded by the 5-minute expiry.
- **Headers** (FR-052): signed responses send `Cache-Control: private,
  no-cache`; public ones send `Cache-Control: no-cache` so intermediaries
  revalidate and a link stops working at once when the channel stops being
  web-public. Both send `ETag` and honour `If-None-Match` with 304. Also
  `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex`.
- **Cost, recorded**: one indexed ID query per request, even for 304s.
  Rate limits (R-15) bound it. If measurement in beta shows this is too
  expensive for very popular web-public channels, a short-lived stored ID
  list for public views only could be added; it is not planned, because it
  would let a message moved out of a web-public channel stay visible for the
  expiry period.
- **Alternatives considered**: The PRD's design, a copy keyed on the view
  path (serves one user's feed to another; rejected in spec D-9). A plain
  5-minute copy per user with no revalidation (keeps serving messages for up
  to 5 minutes after access is removed; fails SC-008).

## R-14. API shape and live updates

- **Decision**: REST endpoints declared in `zproject/urls.py` with
  `@typed_endpoint` views in a new `zerver/views/channel_feeds.py` and
  `zerver/views/feed_links.py`; see [contracts/rest-api.md](./contracts/rest-api.md).
  All are documented in `zerver/openapi/zulip.yaml` with a changelog entry
  created by `tools/create-api-changelog` (FR-065).
- **Live updates** (FR-028): a new `channel_feed` event with `add`, `update`
  and `remove` operations, typed in `zerver/lib/event_types.py` and checked in
  `zerver/lib/event_schema.py`. Feeds are **not** added to the `/register`
  response; the panel loads them with `GET` when opened and applies events
  while open. This follows the existing `realm_export` event, which is also
  not part of register state.
- **Rationale**: Feeds are looked at rarely; putting up to 500 of them in
  every client's initial payload costs every page load. It also avoids having
  to send synthetic add/remove events whenever a user gains or loses access
  to a channel.
- **Recipients**: users who can access the channel's content. Two payload
  variants are sent, one with the full address to the creator, owners and
  administrators and one with the host only to everyone else (FR-033).
- **Unverified**: Whether an existing helper returns exactly "user IDs with
  content access to this channel" (`can_access_stream_metadata_user_ids` in
  `zerver/lib/streams.py` is about metadata, which is wider for public
  channels and guests). A helper may need to be written next to it.

## R-15. Rate limits

- **Decision**: New domains in `RATE_LIMITING_RULES`
  (`zproject/default_settings.py`) using the classes in
  `zerver/lib/rate_limiter.py`: `channel_feed_preview_by_user`
  (`rate_limit_user`), `feed_link_by_ip` (`rate_limit_request_by_ip`), and a
  new `RateLimitedObject` subclass keyed on user and canonical view for
  `feed_link_by_link` (FR-010, FR-053). The per-address limit runs before the
  signature is examined, so guessing is limited too. Limited requests get
  429 with `Retry-After`.
- **Rationale**: Existing mechanism; per-link and per-address keys keep one
  reader from affecting others.

## R-16. Keeping signatures out of logs

- **Finding**: Zulip's request log line uses `request.path`, without the
  query string (`zerver/middleware.py`). The nginx access log
  (`puppet/zulip/files/nginx/zulip-include-frontend/app`,
  `combined_with_host_and_time`) records the request line, which includes
  the query string.
- **Decision** (FR-070): add an nginx `location /feed/` that uses an access
  log format built from `$uri` instead of `$request`; make sure the feed view
  never logs `request.get_full_path()`; add `sig` to the parameters scrubbed
  from error reports. Analytics count requests only (FR-069).
- **Unverified**: The exact place where Sentry request data is scrubbed, and
  whether the development proxy logs query strings.

## R-17. Audit trail and measurement

- **Decision** (FR-068): new `AuditLogEventType` values in
  `zerver/models/realm_audit_logs.py` in an unused block (for example
  1101–1108; 1001 is the highest organization-level value in use below the
  remote-server range): feed created, updated, deleted, company-network mark
  changed, feed links reset, feeds exported, feeds imported. The realm
  setting change uses the existing realm-property audit entry. `extra_data`
  holds changed field names and, for the address, the host only.
- **Decision** (FR-069): `LoggingCountStat`s in `analytics/lib/counts.py`,
  following `invites_sent::day`: items posted per day, fetch failures per day
  with the cause as subgroup, feed-link requests per day with
  `reused`/`rendered` as subgroup. Feeds per organization is counted from
  the table.

## R-18. Organization data export and OPML

- **Decision**: `ChannelFeed` and `ChannelFeedItem` are added to the realm
  export in `zerver/lib/export.py` with the credentials column excluded;
  `UserFeedLinkSecret` goes in `NON_EXPORTED_TABLES`. On import
  (`zerver/lib/import_realm.py`), feeds that had authentication are paused
  with `needs_credentials=True`, and company-network marks are cleared.
- **OPML** (FR-056 – FR-060, GA): export writes OPML 2.0 with name, address,
  and Zulip-namespaced attributes for channel name, topic, interval and
  authentication type. Import parses with the same safe parser (R-3), caps
  file size and entry count, validates every entry with the same function as
  a hand-added feed (R-9), and runs in one transaction so a rejected file
  creates nothing. Entries that fail validation are skipped and reported.
- **Note**: exported addresses may contain personal tokens (spec D-7). OPML
  export is restricted to owners and administrators, who can already see
  full addresses.

## R-19. Web app

- **Decision**: New TypeScript modules under `web/src/` and Handlebars
  templates under `web/templates/`, following existing settings panels such
  as `settings_folders.ts` / `admin_channel_folders.hbs` and
  `settings_linkifiers.ts`, with `dialog_widget.ts` for the add/edit form.
  Entry points: the channel popover (`stream_popover.ts`), a tab in channel
  settings (`stream_edit.ts`, `stream_edit_toggler.ts`), an organization
  settings section (`settings_sections.ts`, `admin.ts`), **Copy feed link**
  in the view menus (`stream_popover.ts`, `topic_popover.ts`,
  `left_sidebar_navigation_area_popovers.ts`, `message_view_header.ts`), and
  **Reset my feed links** in `settings_account.ts`. Server data comes through
  `state_data.ts`; events through `server_events_dispatch.js`.
- **Unverified**: Which menu the app treats as "the view menu" for direct
  message conversations and searches. If there is no existing menu for those
  views, where to put **Copy feed link** is a UX decision to raise, not to
  make silently (AGENTS.md, "What Not To Do").

## R-20. RSS integration page (Story 8)

- **Finding**: RSS is registered in `zerver/lib/integrations.py` as
  `PythonAPIIntegration("rss", ...)`, whose page text is
  `{directory_name}/doc.md` from the separately maintained Python API
  package. No RSS `doc.md` is tracked in this repository.
- **Decision**: The link required by FR-066 is added on the server side, in
  how the RSS integration page is rendered, and shown only when Channel
  Feeds is enabled. It opens the add-feed form in the web app. The form
  looks up the organization's active bots whose name or last client marks
  them as RSS bots, fills in the most recent channel and topic one of them
  posted to, and after saving offers to deactivate the bot to its owner or
  an administrator, using the existing bot deactivation endpoint. The bot's
  API key is not read.
- **Unverified**: How an "active RSS bot" can be recognised reliably (client
  name recorded for its messages is the likely signal), and where the page
  rendering can add a link without editing the external `doc.md`. If neither
  is practical, the fallback is a change to `doc.md` in the Python API
  repository plus a plain link, which is a separate pull request there.

## Decisions needing confirmation

The specification lists D-1 to D-11 as needing confirmation before planning.
Nobody was available, so this plan implements them as written. In addition,
planning made these choices:

| # | Choice | Where |
|---|--------|-------|
| P-1 | Sponsored Standard organizations get Channel Feeds | R-9 |
| P-2 | "Zulip Cloud" is recognised by the organization's plan type not being self-hosted | R-10 |
| P-3 | An item can be dropped, never duplicated, if the server crashes mid-post | R-6 |
| P-4 | Feed links revalidate on every request; edits and deletions show up at once instead of within 5 minutes | R-13 |
| P-5 | Topic feed links follow moved topics through the `with` term | R-11 |
| P-6 | Feeds are loaded on demand, not in the initial page payload | R-14 |
| P-7 | Preview runs inside the web request (up to 10 seconds) | R-5 |
| P-8 | No new Python dependency for feed parsing | R-3 |
| P-9 | Bots cannot have feed links | R-11 |
