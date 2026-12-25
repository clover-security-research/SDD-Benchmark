# Phase 0 Research: Channel Feeds

Every claim about existing behavior below was checked in this checkout; the file named is where it was found. Claims about third-party software that could not be run here are marked **Verify**. There are no open NEEDS CLARIFICATION items.

## R1. Who posts: a per-organization Feed Bot, created on first use

- **Decision**: A bot user in each organization with address `settings.FEED_BOT` (`feed-bot@zulip.com`). `get_or_create_feed_bot(realm)` creates it when the first feed is saved, using `do_create_user` with no owner, no role above member and `add_initial_stream_subscriptions=False`. It is added to `DISABLED_REALM_INTERNAL_BOTS`, which supplies the setting without creating bots everywhere.
- **Rationale**: FR-005 requires subscribing it to private channels. Cross-realm bots such as Notification Bot live in another realm, so their subscriptions would break exports and subscriber lists. Creating it lazily needs no upgrade step (`create_realm_internal_bots` is not called by the upgrade scripts) and adds no bot to organizations that never use feeds.
- **Consequences that must be implemented**:
  1. *Posting*: `check_stream_access_based_on_can_send_message_group`, `access_stream_for_send_message` and `check_for_can_create_topic_group_violation` (`zerver/lib/streams.py`) exempt only cross-realm bots. Add `is_feed_bot(user)` to those exemptions, after the same-realm and archived-channel checks.
  2. *Takeover*: `UserProfile.can_admin_user` returns true for any administrator, so an administrator could regenerate the bot's API key and read every private channel it is subscribed to. `can_admin_user` must return false for the Feed Bot, and every bot/user management path (key, owner, role, name, deactivation) must refuse it. This is what makes "gives no person additional access" true.
  3. *Identity*: `is_feed_bot` checks `is_bot`, the reserved address **and** no owner. The address is also reserved in `zerver/forms.py`, `zerver/lib/email_validation.py` and bot creation.
  4. *Clients*: set `is_system_bot` for it in `zerver/lib/users.py`, so existing web checks hide the edit controls. Use a static avatar.
- **Alternatives considered**: Cross-realm bot (free posting exemption, but conflicts with FR-005). A bot owned by the feed's creator (stops when they leave, which is the problem being fixed). `REALM_INTERNAL_BOTS` (creates a user in every organization and needs an upgrade step).

## R2. Scheduling and isolation: one supervised process with a fetch pool

- **Decision**: New management command `process_channel_feeds`, run by supervisor beside `deliver_scheduled_messages`. The main thread claims due feeds, a `ThreadPoolExecutor` (default 32) does network I/O only, and the main thread parses, posts and records each result in its own transaction.
  - Claim: `SELECT … FOR UPDATE SKIP LOCKED` on `next_check_at <= now()`, moving `next_check_at` forward in the same transaction. Running two copies is therefore safe.
  - Claim only when a thread is free, and at most 8 in flight per organization, so one organization's slow feeds cannot fill the pool.
  - Poll every 5 seconds, so a new feed's first items appear within seconds.
- **Rationale**: Fetches are almost all waiting. At 10 s worst case, one sequential worker manages 6 feeds a minute; 32 threads manage 192, and far more when feeds are healthy. A separate process cannot delay queues or web requests (FR-020). Threads never touch the ORM or the database.
- **Stale results**: Each claim carries `fetch_generation`. It is incremented by any change to address, authentication, mark, channel or paused state. A result whose generation no longer matches is discarded.
- **Alternatives considered**: A RabbitMQ queue (needs the same scheduler plus several ~100 MB worker processes for equal concurrency). `deferred_work` (slow feeds would delay other work). Cron (one-minute granularity and overlapping runs).
- **Files that list such processes**: `zulip-once.conf.template.erb`, `scripts/restart-server`, `scripts/stop-server`, `tools/run-dev`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `puppet/kandra/files/process_exporter.yaml`, `computed_settings.py` logging, `docs/production/troubleshooting.md`.

## R3. Posting each item at most once

- **Decision**: In one transaction: lock the feed row, check the generation, `bulk_create(ignore_conflicts=True)`-style insert of `ChannelFeedItem` keyed on unique `(feed, identifier_hash)`, send messages only for rows this transaction inserted, save `ETag`/`Last-Modified` and health. `do_send_messages` already sends its events on commit.
- **Rationale**: Items, messages and the conditional-request state commit or roll back together, so a crash can neither lose nor repeat an item (FR-016). Storing the `ETag` earlier would lose items after a crash.
- **Note**: `bulk_create(ignore_conflicts=True)` does not report which rows were inserted. With the feed row locked, selecting existing hashes first is exact; the unique constraint is the backstop.
- **Retention of records**: Kept while the feed exists. Pruning would allow an old item that reappears to be posted again.

## R4. Fetching public feeds

- **Decision**: `ChannelFeedSession(OutgoingSession)` with `role="channel_feeds"`, streaming, `allow_redirects=False`, and our own loop of at most 5 redirects so that credentials, marks and permanent-redirect rules are decided per hop.
- **Total 10 s limit**: `requests` timeouts apply per socket read, so a server sending one byte a second would never time out. The adapter uses a connection class that arms a timer after connecting and shuts the socket down at the deadline, which also interrupts slow headers. All hops share one deadline. For direct connections (R5), name lookup cannot be interrupted, so it is bounded by the resolver's own timeout and the deadline is checked straight after it.
- **2 MB after decompression**: Request only `gzip` or `identity`, read raw bytes, and decompress with `zlib.decompressobj().decompress(data, max_length)`, so a compressed bomb never expands in memory.
- **Proxy refusals**: When Smokescreen refuses a destination it answers plain-`http` requests itself with 407, an `X-Smokescreen-Error` header and text that can include the resolved internal address. Such a response must be reported as "address not allowed", never as the site's response in a preview or notice. **Verify** the header against the installed Smokescreen version.
- **Errors**: `requests` and `urllib3` exception text contains the full URL. The fetcher returns an error code from a fixed list and never `str(e)`, and raises `from None`.
- **Alternatives considered**: `response.content` with `timeout=10` (neither a total limit nor a size limit).

## R5. Company-network feeds: a checked direct connection

- **Decision**: `InternalFeedSession` connects directly, without the proxy. For every connection it resolves the host, keeps only addresses that pass `check_internal_destination`, connects to that exact address, and still uses the hostname for `Host`, SNI and certificate checks. Each redirect repeats this.
- **Rule for an address** (IPv4-mapped IPv6 is unwrapped first), refusal first:
  1. Refuse loopback, link-local, unspecified, multicast, reserved, and cloud metadata addresses (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`).
  2. Refuse any address belonging to this host. A UDP socket `connect()`ed to the target whose own address equals the target identifies these without a new dependency.
  3. Refuse addresses of the configured PostgreSQL, Redis, RabbitMQ, memcached, Tornado, Camo, KaTeX, tusd and outgoing-proxy hosts, and anything in `CHANNEL_FEEDS_DENIED_NETWORKS` (for other Zulip hosts in a multi-server deployment).
  4. Allow only if in `CHANNEL_FEEDS_APPROVED_NETWORKS`. Public addresses are refused too: marked feeds reach approved networks only (SC-006).
- **Environment traps**: Supervisor sets `HTTP_proxy`/`HTTPS_proxy`, so the session needs `trust_env = False`. That also disables `REQUESTS_CA_BUNDLE`, which is how `custom_ca_path` in `zulip.conf` works and which intranet sites are likely to need, so pass it to `verify` explicitly. `trust_env = False` also prevents `.netrc` credentials being sent.
- **Availability**: Offered only if the approved list is non-empty and `settings.CORPORATE_ENABLED` is false (that is, not Zulip Cloud). A Django system check rejects malformed entries.
- **Alternatives considered**: Existing `[http_proxy] allow_ranges` — it opens those networks to every outgoing request, and its allow rules override deny rules (`docs/production/system-configuration.md`), contradicting FR-034. A second Smokescreen — has the same precedence and also allows all public hosts. Checking the name before calling `requests` — defeated by a DNS answer that changes between the check and the connection.
- **Limitation to document**: Servers that can reach the intranet only through a proxy are not supported.

## R6. Parsing without a new dependency

- **Decision**: `lxml` (already a production dependency) with `resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False, recover=True`; match elements by local name; `orjson` for JSON Feed. An HTML root or unknown root is "not a feed". Refuse documents over 5,000 items or with JSON nested beyond a fixed depth.
- **Rationale**: Real feeds are often slightly malformed; `recover=True` accepts them, while libxml2's own depth and entity-expansion limits remain active because `huge_tree` is off.
- **Dates**: `email.utils.parsedate_to_datetime` for RSS and Django's `parse_datetime` for Atom/JSON. Naive values are UTC; unparseable values are undated. Python 3.10 is supported, so `datetime.fromisoformat` is not enough.
- **Item identity**: SHA-256 of a type prefix (`id:`, `link:`, `fp:`) and the value; the fingerprint covers title, date and content.
- **"Newest"**: by date; undated items keep document order after dated ones; if no item is dated, document order.
- **Alternatives considered**: `feedparser` (no JSON Feed in its stable release, its own HTML sanitizer, new dependency). `defusedxml` (rejects malformed XML and any `<!ENTITY>`).

## R7. Making feed text safe

- **Decision**: One module, `zerver/lib/channel_feeds/format.py`, is the only path from feed data to message text or topic.
  - HTML goes through a subclass of `ZulipMarkdownConverter` (`zerver/lib/markdown/from_html.py`) that keeps links only when they are absolute `http`/`https`, after resolving against the item's link. Images become links.
  - Zulip's Markdown **has no backslash escaping** (stated in `from_html.py`). So, on the *final* text, a zero-width space is inserted after `@` when followed by `*` or `_*`, and after `#` when followed by `**`. Running it last matters: `@<b>all</b>` only becomes `@**all**` during conversion.
  - Titles and authors: collapse whitespace, remove control characters and brackets, and break up `**`, backticks and `$$`.
  - Every message starts with `**[`, `**` or fixed text, so `/poll`, `/todo` and `/me` cannot apply.
  - Bare email addresses and non-web links stay text; any `mailto:` or relative link is dropped to its label.
- **Second check**: `check_message` returns the rendering result before sending. If it reports any user, group, topic or channel mention, or a link with another scheme, send the plain-text form in a code block and log the feed ID.
- **Truncation at 1,000 characters**: Convert block by block. The block that crosses the limit is replaced by its plain text cut at a word boundary plus "…". Formatting is never cut, so nothing can be left open.
- **Fenced excerpts** in notices and previews: fence longer than any run of backticks inside. Previews of raw responses are inserted with `textContent`.

## R8. Secrets at rest

- **Decision**: New secret `channel_feeds_encryption_key` in `zulip-secrets.conf`, generated by `scripts/setup/generate_secrets.py` (already run on install, upgrade and provision). `cryptography`'s `Fernet`, already a production dependency.
  - `encrypted_credentials` holds `{type, site, username|header_name, secret}`. The **site is inside the encrypted value** and is compared to the request's scheme, host and port immediately before sending. FR-027 therefore holds at a single point, whatever edit, redirect or bug came earlier.
  - Private addresses go in `encrypted_url`; others in `url`. `host` is always stored for display.
- **Missing key**: saving such a feed fails with an explanation. **Changed key**: decryption fails, and the feed is paused as `needs_secrets`. Other feeds are unaffected.
- **In memory**: credentials and URLs are carried in a small class whose `repr` is redacted, because Sentry records local variables.
- **Alternatives considered**: Deriving from `SECRET_KEY` (rotating it would silently destroy credentials).

## R9. Keeping secrets out of logs and reports

Places in this repository that would leak without a change:

| Place | Leak | Change |
|---|---|---|
| nginx `access.log` (`combined_with_host_and_time`) | `sig` in the request line | `location /feed/` with a log format using neither the query nor the path |
| nginx `error.log` | full request line on upstream errors | `error_log … emerg` in that location |
| uWSGI request logging (no `disable-logging` in `uwsgi.ini.template.erb`) | full URI with query | `log-format` using `%(var.PATH_INFO)`. **Verify** on a production install |
| Django `server.log` | logs `request.path` only, so no signature, but search words are in the path | log only operator names, as `get_messages_backend` does |
| Sentry (`send_default_pii=True`) | query strings, request bodies | drop both for feed endpoints in `before_send` and `before_send_transaction` |
| `ZulipExceptionReporterFilter` | does not mask `url`, `username`, `header_value` | add them |
| Worker logs | URLs in exceptions | R4 error codes; log feed ID only |

Operators' own reverse proxies and load balancers log on their own; the documentation must say so.

## R10. Feed link format

- **Decision**: `/feed/<path>.atom|.json?u=<id>&sig=<hex>`, with a grammar of its own using IDs only ([contracts/feed-links.md](contracts/feed-links.md)). The **server** builds links from a narrow sent by the client.
- **Signature**: HMAC-SHA256 with the user's secret over a version, realm ID, user ID and the exact path including the extension; compared in constant time. A dummy secret is used for unknown users.
- **Secret**: table `FeedLinkSecret`, one row per user, created on first link. Not a `UserProfile` field, because those are cached and exported.
- **Path trap**: nginx passes `$document_uri` as `PATH_INFO`, which merges repeated slashes and decodes `%`. The path must have no empty segment and no `%`. Zulip's dot-encoding covers the second. For the empty ("general chat") topic the grammar has its own segment, `empty-topic`.
- **Following moves**: topic links end in `/with/<message id>`, using the latest accessible message, and reuse `update_narrow_terms_containing_with_operator`, which also gives the specified fallback when that message is gone.
- **Alternatives considered**: Reusing the web app's `#narrow` slugs (they contain channel and user names). Signing in the browser (would expose the secret to JavaScript).

## R11. Access on every request

- **Decision**: Run the same query as the message view on every request: `clean_narrow_for_message_fetch`, `fetch_messages`, `messages_for_ids`, in the same `REPEATABLE READ` transaction as `get_messages_backend`. A preparatory commit extracts that block into a shared function so that there is one implementation of access control.
- **Rationale**: `fetch_messages` already handles channel access, protected history, guests, plan history limits and stale `UserMessage` rows, and `messages_for_ids` hides inaccessible senders. Nothing about access is reimplemented.
- **Unusual cases**:
  - Any `JsonableError`, `BadNarrowOperatorError` or missing object after a valid signature gives the generic empty feed.
  - **Soft-deactivated users**: someone who reads only by feed reader does not open Zulip, so becomes `long_term_idle` and stops getting `UserMessage` rows. Their search, mention and protected-history feeds would silently go stale. Call `reactivate_user_if_soft_deactivated` first, as `/register` does.
  - **Muted users**: hidden by the client, not the server (`exclude_muting_conditions`). Add negated `sender` terms so that feeds match the view.
- **Unsigned links**: allowed only when `realm.allow_web_public_streams_access()` and `access_web_public_stream` succeed, using the spectator query with `channels:web-public`. All failures are the same 404 as an invalid signature.

## R12. Reusing content safely

- **Decision**: After access checks and message lookup, compute a fingerprint: SHA-256 of format version, format, feed title, self link without signature, and the full visible message data. It is both the `ETag` and the cache key of the finished document (24 h in memcached).
- **Rationale**: Identical content is a precondition of a hit, so FR-044 holds by construction. 500 readers of a channel share one document, private views never collide, and lost access changes the list and so the fingerprint. Message data comes from the existing `to_dict` cache, which edits and deletions already invalidate, so changes appear on the next request rather than after a delay.
- **Cost**: one indexed ID query and one memcached multi-get per request.
- **Metric**: 304 and cache hits count as reused. A reader polling an unchanged view gets a 304, so personal feeds also meet 90%.
- **Self link**: the document must not contain `u` or `sig`, or no document could be shared.
- **Alternatives considered**: Keying by view for 5 minutes (would share mentions between users and serve removed users). Keying by user and view (safe only with the same checks, and shares nothing).

## R13. Live updates

- **Decision**: Event `{"type": "channel_feeds", "stream_id": N}` to users who can list that channel's feeds, meaning "refetch". It carries no feed data, and `/register` gains no feed list.
- **Withdrawal**: Because clients hold data only while a panel is open, they drop it and refetch on `subscription`, `stream`, `user_group` and own-role `realm_user` events, which are already sent on access loss. The server check decides the result. Audience and `GET` use one shared function.
- **When**: on create, edit, delete, pause, resume and a health *change* — not on each check, which would create an event per feed every few minutes.
- **Alternatives considered**: Full data in events (needs a correct removal event in every permission path in `actions/streams.py`, `users.py` and `user_groups.py`; one omission leaks data).

## R14. Preview in the web request

- **Decision**: Preview runs synchronously in the request, using the same `fetch_feed` as the worker.
- **Rationale**: The limit is 10 s against a 55 s `harakiri`. Rate limits (per user 10/min, per organization 30/min) keep it from occupying all processes; small servers have as few as 3, so there is also a server-wide limit of 2 simultaneous previews using Redis, answering 429 when exceeded.
- **Saving** does not fetch, unless name or topic was omitted, when the feed title is needed. The worker does the first posting (R2).

## R15. Export, import and organization data

- **Decision**: `ChannelFeed`, `ChannelFeedItem` and `FeedLinkSecret` go in `NON_EXPORTED_TABLES`. OPML is the way to move feeds, and the help page says so.
- **OPML**: `<outline type="rss" text title xmlUrl>` with attributes in a `zulip:` namespace. Read with the parser settings of R6, except `recover=False`. Limits: 1 MB, 1,000 entries. Imported feeds have a random delay within their interval on the first check.
- **"Cannot see"**: Administrators have metadata access to all private channels, so FR-046 is applied using *content* access. The response states how many feeds were omitted.

## R16. Metrics

- **Decision**: `LoggingCountStat`s on `RealmCount`: `channel_feed_items_posted::day`, `channel_feed_fetch_failures:cause:day` and `feed_link_requests:served:day`. New command `channel_feed_stats` prints them and the current number of feeds.
- **Rationale**: Uses the existing analytics system and needs no web interface on self-hosted servers. Subgroups are fixed codes, never addresses.

## R17. Web interface placement

- **Decision**: "Feeds" tab in channel settings (`stream_edit_toggler.ts`); **Organization settings → Channel feeds** page; "Add feed" in the channel menu.
- **Copy feed link**: added to the existing channel, topic and starred-messages menus. `left_sidebar_navigation_area_popovers.ts` has no mentions menu, and there is no menu for a direct message or search view, so a "View options" button is added to the message view header (`message_view_header.ts`), which exists for every view.
- **For design review**: the header button is new, visible interface; it is the smallest addition found that satisfies FR-037.

## R18. Replacing `zulip_rss`

- **Decision**: The page's text comes from the installed `zulip` package, so `PythonAPIIntegration("rss", …)` gets its own `doc` in this repository, linking to `#organization/channel-feeds/migrate`. After saving, the form lists bots the user may already administer and calls the existing deactivation endpoint on confirmation.
