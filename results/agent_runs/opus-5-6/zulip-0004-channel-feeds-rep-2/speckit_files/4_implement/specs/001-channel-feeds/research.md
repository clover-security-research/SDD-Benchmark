# Research: Channel Feeds

Phase 0 output for [plan.md](./plan.md). Every technical unknown is resolved here. Decisions are numbered R1–R20 so that the plan, the data model, the contracts and later `tasks.md` can refer to them. "Verified" means that the named code was read in this checkout; anything not verified is listed under [Open items](#open-items).

## R1. Who sends feed messages, and how the bot appears as a subscriber (FR-009, FR-025)

**Decision**: Add `FEED_BOT = "feed-bot@zulip.com"` as a new cross-realm system bot: an entry in `INTERNAL_BOTS` and in `CROSS_REALM_BOT_EMAILS`. Give it real `Subscription` rows in the private channels it posts to, made through `bulk_add_subscriptions` / `bulk_remove_subscriptions`, whose `user.realm_id == realm.id` assertions are relaxed to also accept cross-realm bots.

**Rationale** (verified):

- `access_stream_for_send_message`, `check_stream_access_based_on_can_send_message_group` and `check_for_can_create_topic_group_violation` already let cross-realm bots through, so no new posting bypass is added to security-sensitive code.
- Clients already receive `cross_realm_bots` in `POST /register`, so the web and mobile apps can display the bot in a subscriber list by user ID. `import_realm.py` (`fix_subscriptions_is_user_active_column`) already copes with subscriptions belonging to cross-realm bots.
- A channel administrator can't unsubscribe the bot by accident, because it isn't a user of their realm. The invariant "subscribed while a feed posts here" is maintained only by our code.

**Consequences to implement**:

- Existing servers need a migration that creates the bot in the system bot realm (`create_internal_realm` only runs on new servers). It must be a no-op on a server without that realm yet, and must work when the bot already exists. Zulip Cloud and self-hosted servers both use `settings.SYSTEM_BOT_REALM`.
- Add the bot to `get_system_bots_avatar_file_name` with `feed-bot.png` and `feed-bot-medium.png`, to `bot_name_to_default_email` in `export.py`, and to the tests that count cross-realm bots.
- Leave the Feed Bot's subscriptions out of realm exports (`_stream_subscription`), since feeds themselves aren't exported (R14). An imported realm would otherwise show a bot with no feeds.
- Importing an export from a server with this feature on an older server fails to look up `feed-bot@zulip.com`; imports already require a server at least as new as the exporter.
- Making a channel private (`do_change_stream_permission`) while it has feeds must also subscribe the bot.
- The bot must not count as a remaining human subscriber where `do_unarchive_stream` checks that a private channel has subscribers.

**Alternatives considered**:

- *A per-realm bot through `REALM_INTERNAL_BOTS`*: subscription is simple, but the bot becomes an ordinary realm user. It needs a new bypass of posting permissions, and its API key is exposed to administrators (`bot_dict_fields`), which would let an administrator read private channels the bot is subscribed to. It can also be renamed or deactivated.
- *A display-only fake subscriber*: every client would need special handling, and FR-009 asks for a real subscription.

## R2. How feeds are scheduled and fetched (FR-017, FR-024, SC-005)

**Decision**: A new long-running management command, `fetch_channel_feeds`, run by supervisor from `zulip-once.conf` beside `deliver_scheduled_messages`. Its main thread owns all database work. A `ThreadPoolExecutor` (`CHANNEL_FEEDS_FETCH_THREADS`, default 10) does only network I/O and parsing, taking and returning plain dataclasses.

1. Every 5 seconds, claim due feeds: `select_for_update(skip_locked=True)` on rows with `next_fetch_at <= now`, not paused, in an active channel and an active realm whose plan includes the feature. Claiming moves `next_fetch_at` forward by one interval and records `fetch_generation`.
2. Hand each claimed feed to the pool, with at most 2 concurrent fetches per destination host and at most half of the pool per realm.
3. Apply each result in its own transaction (R3).

New feeds get `next_fetch_at = now` and other feeds are spread with jitter of up to 10% of the interval, so that they don't all run together.

**Rationale**: Workers in `zerver/worker/` run either as one process each or as threads of one process on small servers (verified in `zulip.conf.template.erb`). `MAX_CONSUME_SECONDS` uses `SIGALRM`, which is disabled when threaded. One slow feed would then hold up every other feed. A thread pool for network waits keeps feeds independent at the memory cost of a single process. Capacity is ample: 10 threads × 900 s ÷ 10 s = 900 worst-case hanging feeds per 15-minute interval. Claims in the database make a second copy of the process harmless, and a crash only delays a feed until its next interval.

**Files that list `deliver_scheduled_messages` and must list the new process** (verified): `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `scripts/restart-server`, `scripts/stop-server`, `tools/run-dev`, `docs/production/troubleshooting.md`.

**Alternatives considered**: a RabbitMQ queue plus a cron dispatcher (blocking on small servers, two moving parts); one process per feed (memory).

## R3. Posting each item exactly once (FR-010, FR-025, FR-027, FR-032, SC-006)

**Decision**: One transaction per fetch result. Lock the `ChannelFeed` row with `select_for_update`, and discard the result if `fetch_generation` has changed, the feed is paused or deleted, or its channel is archived. Then insert `ChannelFeedItem` rows with `ignore_conflicts`, prepare messages for the items that are really new, and call `do_send_messages` in the same transaction.

**Rationale** (verified): `do_send_messages` is `@transaction.atomic(savepoint=False)` and sends its events on commit, so item rows and messages commit or roll back together. A crash before commit posts nothing and remembers nothing. The unique constraint on `(feed, item_key)` covers overlapping fetches.

Rules applied inside the transaction:

- **First fetch** (`newest_item_date` and all item rows absent): remember everything, post the 3 newest.
- **`rebaseline_pending`** (set when a person changes the address of a feed that has already processed items): remember without posting every item dated at or before `newest_item_date`, and every undated item. Then clear the flag.
- **Otherwise**: new items are posted oldest first. If there are more than 10, the 10 newest are posted, followed by one "and N more" message.
- `newest_item_date` never moves backwards, and dates in the future are clamped to the fetch time. A feed publishing an item dated 2099 would otherwise suppress everything after an address change.
- An item whose message can't be rendered is remembered and skipped, so that it doesn't block the feed.
- Items are considered in feed order when undated; at most 1,000 entries per fetch are read.

**Item identity** (FR-001): SHA-256 of a type prefix plus the `guid`/`id`; else the link with its scheme removed, so that a permanent `http` → `https` redirect (FR-022) doesn't make old items look new; else title, summary and author. The date is left out of the content fingerprint, because some generators emit the current time on every fetch.

Item rows are kept for the life of the feed. Pruning is deliberately left out: a pruned item that reappears would be reposted, which breaks SC-006.

## R4. Parsing RSS, Atom and JSON Feed (FR-001, FR-018)

**Decision**: A small normalizing parser, `zerver/lib/channel_feeds/parser.py`, using `lxml.etree` and `orjson`. No new dependency. The XML parser is created with `resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False, recover=True`. Elements are matched by local name, which covers RSS 0.9x/2.0 and Atom 1.0 namespaces. Dates are read with `email.utils` and then `datetime.fromisoformat`. Any document with a `<!DOCTYPE` containing an internal subset is rejected before parsing.

**Rationale**: `lxml` 6.1.3 and `orjson` are already dependencies (verified in `uv.lock`). `recover=True` handles the malformed XML common in real feeds, which strict parsers such as `defusedxml` reject. The input is bytes already fetched by us, so the parser never sees a URL.

**Alternatives considered**: `feedparser` (new dependency, and `parse()` fetches when given something that looks like an address, a hazard for FR-018); `defusedxml.ElementTree` (safe, but strict).

## R5. Fetching with limits, redirects and credentials (FR-018 to FR-022)

**Decision**: `zerver/lib/channel_feeds/fetch.py` has one entry point, used by both preview and the scheduled command, so that FR-005 holds by construction. It performs each hop itself with `allow_redirects=False`.

- **Session**: `OutgoingSession` for ordinary feeds, which goes through Smokescreen; `CompanyNetworkSession` (R6) for marked feeds. On both, automatic `~/.netrc` credentials are disabled by setting an explicit `auth` callable, since `requests` would otherwise add them.
- **10 seconds in total**: one deadline spans all hops. Each socket operation gets the remaining time as its timeout, and a watchdog timer closes the connection at the deadline, because per-read timeouts alone don't stop a server that sends one header byte at a time.
- **2 MB after decompression, in total**: send `Accept-Encoding: gzip`, read raw bytes with `stream=True`, and decompress with `zlib.decompressobj` using `max_length`. Any other content encoding is a failure.
- **Redirects**: at most 5. Only `http` and `https` targets are allowed. The destination rules run again for each hop.
- **Same site** means the same scheme, host and port, or `http` port 80 → `https` port 443 on the same host. A feed with credentials that is redirected elsewhere fails with cause `redirect_other_site`, naming the new host. Credentials are attached per hop, never by a session default.
- **Permanent redirects**: the stored address is updated only if every hop up to it was 301 or 308, and for feeds with credentials or the company-network mark, only on the same site. Validators are cleared. Credentials, the mark, the private label and `rebaseline_pending` are unchanged.
- **`user:password@` in an address** is removed from the request URL and sent as Basic authentication under the same rules, and the feed counts as having credentials. It can't be combined with a separate authentication type.
- **Validators**: `ETag` and `Last-Modified` are stored only from a 200 response at the final address, limited to 512 characters and checked for control characters before being sent back.
- **Errors** are mapped to a fixed set of causes ([data-model.md](./data-model.md#failure-causes)). Exception text is never logged or shown, since `requests` exceptions contain the full address.

## R6. Company-network fetching (FR-039 to FR-043, SC-011)

**Decision**: Three server settings, all empty by default:

| Setting | Meaning |
|---|---|
| `CHANNEL_FEEDS_INTERNAL_DESTINATIONS` | CIDR ranges and domains (`corp.example.com` or `*.corp.example.com`) that marked feeds may reach |
| `CHANNEL_FEEDS_INTERNAL_REALMS` | Subdomains allowed to use it. `None` allows it only if the server has exactly one active organization besides the system bot realm |
| `CHANNEL_FEEDS_BLOCKED_DESTINATIONS` | Extra addresses never to reach, for supporting services we can't discover |

Marked feeds don't use Smokescreen. `CompanyNetworkSession` mounts an adapter whose connection class overrides `_new_conn`: resolve the name once, check **every** returned address, then open the socket to one of the checked addresses. The host name is still used for TLS verification, SNI and the `Host` header. This closes the gap between checking and connecting (DNS rebinding). The session sets `trust_env = False`, because supervisor sets `HTTP_proxy` and `HTTPS_proxy` for our processes (verified), and passes the custom CA bundle explicitly.

An address is refused if any of these applies, even inside a permitted range:

- loopback, unspecified, link-local, multicast, reserved or broadcast. IPv4-mapped, 6to4 and NAT64 forms are unwrapped first;
- known metadata addresses outside link-local: `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`;
- the server's own addresses. For a candidate IP, `connect()` on a UDP socket sends no packet; if the kernel then reports the same address as the local end, the destination is this machine. This covers every interface without a new dependency;
- the resolved addresses of `EXTERNAL_HOST`, `REALM_HOSTS`, the database hosts, RabbitMQ, memcached, Redis, the outgoing proxy, SMTP, LDAP, Camo and the S3 endpoint, read from settings and re-resolved at most once a minute;
- anything in `CHANNEL_FEEDS_BLOCKED_DESTINATIONS`;
- anything not matched by `CHANNEL_FEEDS_INTERNAL_DESTINATIONS`. A domain entry permits whatever that name resolves to, subject to the refusals above.

Availability (`company_network_feeds_available(realm)`) requires `not settings.CORPORATE_ENABLED`, a self-hosted plan type, a non-empty destination list and a permitted realm. It is evaluated at preview, on save and at every fetch (FR-043).

**Rationale**: `allow_ranges` in Smokescreen applies to all outgoing requests, including webhooks that any member can configure, so using it would open the internal network to far more than marked feeds. Smokescreen also has no notion of which feed or realm is asking; `X-Smokescreen-Role` is unused (documented in `OutgoingSession`).

**Alternatives considered**: a second Smokescreen instance with its own ACL (another service to run, and it can't know the realm or the supporting services); editing Smokescreen's ACL per host (the current cause of the 48 tickets).

**Ordinary feeds** rely on Smokescreen as FR-019 says. A Smokescreen refusal is reported as `destination_not_permitted`. Two existing conditions are documented for operators rather than changed: `allow_ranges` also applies to ordinary feeds, and an empty proxy `host` removes the protection. The development environment uses no proxy (verified in `outgoing_http.py`), so SSRF checks for ordinary feeds can't be tested there.

## R7. Secrets at rest and in memory (FR-011 to FR-013, SC-009)

**Decision**: Encrypt with AES-256-GCM (`cryptography`'s `AESGCM`, already used in `zerver/views/auth.py`). The key is a new secret, `channel_feed_credentials_key`, exposed as `settings.CHANNEL_FEED_CREDENTIALS_KEY`. Each value is stored as a version byte, a random 12-byte nonce and the ciphertext. The associated data is `channel_feed:{realm_id}:{field}`, so that a ciphertext can't be moved to another realm or field.

- The name is added to `AUTOGENERATED_SETTINGS` in `generate_secrets.py`. Installation and `upgrade-zulip-stage-3` both run that script (verified), and `token_hex(32)` gives 32 bytes.
- Without a valid key, creating feeds and changing addresses or credentials fails with `CHANNEL_FEEDS_KEY_MISSING`, and the UI shows the reason. Existing feeds stop fetching; they aren't marked as failing.
- Decrypted values are held in `pydantic.SecretStr`, whose `repr` is masked. This matters because Sentry records local variables from stack frames.
- Only `address_host` is stored in clear.

**Leak paths found in this codebase, each needing work**:

| Path | Handling |
|---|---|
| nginx `access.log` records `$request`, with the query string | R11 |
| Sentry gets request bodies and query strings (`send_default_pii=True`) | Extend `add_context` in `zproject/sentry.py` to drop `request.data`, `query_string`, `cookies` and the query part of `url` for `/feed/` and `channel_feeds` paths, and register the same function as `before_send_transaction` |
| `requests` exceptions and `urllib3` debug logs contain addresses | Map to causes; never use `logging.exception` around a fetch |
| Error pages echoing a submitted secret | `redact_secrets` removes each secret in raw, URL-encoded and Base64 form, and the full address, its path and its query, before anything is stored or returned |
| Worker error files record events | Not used: R2 doesn't put feeds on a queue |

## R8. Detecting private addresses (FR-014)

**Decision**: One server function, `address_looks_private(url)`: true if the address has user info or a query string, or a path segment of at least 16 characters that looks random (mixes letters and digits with Shannon entropy ≥ 3.5 bits per character, or is a UUID or a hexadecimal string). The preview response returns `address_looks_private` and the form preselects it, so that the rule isn't duplicated in TypeScript. Create, update and import use the same function if the value is omitted. PATCH refuses `address_is_private: false` unless `address` is in the same request.

## R9. Turning feed content into a safe message (FR-025, FR-026, SC-012)

**Decision**: `zerver/lib/channel_feeds/formatting.py` converts the summary with a subclass of `ZulipMarkdownConverter` (the converter used for incoming email), then neutralizes Zulip syntax, truncates to 1,000 characters and assembles the message.

- Zulip Markdown has no backslash escaping (verified in `from_html.py`), so escaping isn't an option. A zero-width space (U+200B) is inserted after `@` when followed by `*` or `_*`, and after `#` when followed by `*`. This breaks every pattern in `mention.py` and the channel and topic link patterns, for silent and wildcard forms too, while the text still reads the same.
- **The content itself must be safe.** Suppressing mentions only at send time isn't enough, because messages are rendered again later, for example by `do_update_embedded_data`.
- Titles and authors lose line breaks, control and bidirectional-override characters, and characters that would end a link or emphasis (`[`, `]`, `*`, `` ` ``). Runs of three or more backticks or tildes in summaries are broken up, so that a code block or spoiler can't swallow the rest of the message.
- Only `http`, `https` and `mailto` links are kept. The converter's `sanitize_url` allows more schemes, so this is a separate check. Relative links resolve against the item link, then the feed address host.
- Links to this server's `/user_uploads/` become plain text. `do_send_messages` claims attachments found in messages, and the Feed Bot must never claim a private file into another channel.
- Messages are sent with `no_previews=True`, so that posting an item doesn't make the server fetch other addresses. `check_message` supports this, but `internal_prep_stream_message` doesn't pass it on; a preparatory commit adds the parameter.
- Truncation happens before the final neutralizing pass and never splits a link.
- Preview calls the same function and renders with `render_message_markdown(..., no_previews=True)`.

**Topics**: `{feed}` and `{author}` are filled in, cleaned and shortened with `truncate_topic`. An empty result falls back to the feed name. `get_stream_topics_policy` is checked at posting time: a channel that only permits the empty topic gets that topic.

## R10. Permissions (FR-003, FR-008, FR-029, FR-031, FR-033, FR-034)

**Decision**: One module, `zerver/lib/channel_feeds/access.py`, is the only place these rules live. Views, import and event recipients all use it.

| Rule | Built from |
|---|---|
| May add or preview | `user_profile.has_permission("can_add_feeds_group")` and not a guest |
| May post to a destination | `access_stream_by_id` (content access, active channel), then `access_stream_for_send_message`, then `check_for_can_create_topic_group_violation` if the topic doesn't exist or its pattern contains `{author}`. Always run as the **person**, never the bot |
| May maintain | owner or administrator; or non-guest, passes "may post" for the feed's current channel, and is subscribed or is the creator |
| May see | administrator, or content access to the channel |

Moving a feed applies "may post" to the destination for everyone, administrators included. Changing a topic checks topic creation again. A maintainer who fails the check gets the same error as for a feed that doesn't exist, unless they can see it.

**Group setting**: `can_add_feeds_group` in `Realm.REALM_PERMISSION_GROUP_SETTINGS` with `allow_nobody_group=True, allow_everyone_group=False, default_group_name=SystemGroups.MEMBERS`. Guests are excluded by `allow_everyone_group=False`. It takes three migrations, like `can_manage_billing_group` (0681–0683): add a nullable column, fill it in, then make it non-null.

## R11. Feed link addresses and signatures (FR-045, FR-050, FR-051, FR-054)

**Decision**: `zerver/lib/feed_links.py`.

- **Secret**: a new table `UserFeedLinkSecret` (one row per user, 32 random bytes), created when a link is first copied. It isn't a `UserProfile` column, so it can't leak through user caches, `values()` calls or exports. Reset replaces it. Deactivating the user deletes it, so old links stay dead if the account is reactivated.
- **Signature**: `HMAC-SHA256(secret, "zulip-feed-link:v1:{realm_id}:{user_id}:{path}")`, where `path` is everything after `/feed/`, including the extension, encoded as unpadded base64url. Compared with `constant_time_compare`.
- **Signing happens on the server.** The secret must never reach a client, so `POST /users/me/feed_links` takes a narrow, checks that the user can open it and returns the addresses. This endpoint isn't in the PRD's list but is required by FR-045.
- **Path**: the web app's `#narrow/` encoding, built by the server from IDs: `channel/9-general/topic/release.20notes/with/12345.atom`. `encode_hash_component` replaces `%` with `.`, and a literal `.` becomes `.2E`, so the extension can't be confused with content and proxies have nothing to decode differently.
- **One "not found"**: a single function builds the response for every failure in FR-050 and FR-055. When there is no such user or secret, an HMAC with a dummy key is computed first, so that timing doesn't reveal which users exist.
- **Logs**: Django logs `request.path`, without the query (verified in `middleware.py`). nginx's `combined_with_host_and_time` format logs `$request`, so a new `location /feed/` uses a format with `$request_method $uri` and no referrer. nginx's error log can still include a request line when the upstream fails; that location sets `error_log` to `alert`. (Implementation found that `crit` isn't enough: nginx logs the request line at that level when the uWSGI socket is missing. The 5xx page also needs its own location under `/feed/`, because nginx logs a request as configured where it ends.)

## R12. Reading a view through a link (FR-046 to FR-049, FR-052, FR-055, SC-010)

**Decision**: Call `fetch_messages` and `messages_for_ids` directly with the link's user, which are the functions behind `GET /messages`. Don't write a new query. The steps are:

1. Verify the signature, then that the user, realm and feature are active.
2. Parse the path with a shared version of `parse_narrow_url`, extended to accept a path. One gap must be fixed first: the server version doesn't decode every operand exactly like `decode_operand` in `hash_util.ts`, so round-trip tests are added for each operator.
3. Resolve the view and check access **explicitly**, before querying:
   - *channel*: `access_stream_common(require_active_channel=False, require_content_access=True)`;
   - *topic*: look up the `with` message. If it exists and the user can access it, use its current channel and topic. If it exists but isn't accessible, access is lost. If it no longer exists, use the channel and topic in the path;
   - *DM, @-mentions, starred, search*: always the user's own; channel terms inside a search are checked as above.
4. Run `fetch_messages` with the newest anchor, `num_before=50`, `num_after=0`.

**Why step 3 is needed** (verified): `fetch_messages` returns an empty result both for an empty view and for no access, but the spec needs a notice in the second case. And `update_narrow_terms_containing_with_operator` silently falls back to the topic named in the path when the message isn't accessible. For a topic moved to a private channel, that would show whatever now has the old name.

**Properties inherited from the reused code**: hidden earlier history (`ok_to_include_history`), leftover `UserMessage` rows (`get_base_query_for_search`), guest limits, and hidden senders (`can_access_sender`). Nothing here marks messages as read, updates presence or records user activity.

**Topic links are signed with `with/<newest accessible message ID>`**. The newest message is chosen because retention policies delete the oldest first. *Limitation*: if that message is deleted **and** the topic was renamed after copying, the link shows the old topic name's messages. A stateless link can't avoid this, and storing link state on each fetch would conflict with FR-046.

**`near`** is removed. Names are replaced by IDs when signing, so renames don't matter.

**Lost access** returns 200 with one entry whose ID and date are constant (the Unix epoch, and an ID derived from the path), so that readers show it once. The feed's own title is then the generic "Zulip" text, without the channel name. The same notice is used when the plan no longer includes the feature.

**Content**: rendered HTML goes through `relative_to_full_url` (from email notifications), which makes links absolute and replaces inline images with links. Avatars are made absolute. Feeds are built with `lxml` after removing characters that XML doesn't allow. JSON Feed uses `orjson`.

**Open links**: with neither `u` nor `sig`, only `channel` and `channel` + `topic` paths are accepted. They require `realm.allow_web_public_streams_access()`, `access_web_public_stream` and, for `with`, `access_web_public_message`, and then call `fetch_messages(user_profile=None, is_web_public_query=True)` with a `channels:web-public` term added. `is_web_public_narrow` alone isn't relied on, as the spec warns. A request with only one of `u` and `sig` is "not found".

## R13. Caching and "not modified" (FR-056, SC-013, SC-014)

**Decision**: Always run the access check and the message ID query. Cache only the finished document, under a key derived from its content.

1. The query returns up to 50 IDs. One more query gets, for each, `MD5(rendered_content)`, `date_sent`, topic, channel and the sender's name and avatar version.
2. `digest = SHA-256(realm_id, path, format, reader class, title, that data, inaccessible sender IDs, format version)`.
3. If `If-None-Match` contains the digest, return 304.
4. Otherwise look up `feed_link:{digest}` in memcached and return the body, or build it and store it for 5 minutes.

*Reader class* is `web-public` for open links, `shared` for channel and topic views, and `user:{id}` for every other view. Two readers of one channel share a body only if they are entitled to exactly the same messages and senders, because that data is in the digest. A subscriber without the earlier history gets a different digest.

**The body must not contain `u` or `sig`.** Because bodies are shared, there is no `rel="self"` link and no JSON `feed_url`; both are optional in their formats.

**Rationale**: a time-based cache of whole responses would be simpler, but could show a message for minutes after it moved to a channel the reader can't see, which SC-010 forbids. The ID query is an indexed `LIMIT 50`; 500 readers every 5 minutes is under 2 requests a second. The rendered content digest is used rather than the edit time because link previews change rendered content without an edit.

Personal responses carry `Cache-Control: private, no-cache`; open ones `public, no-cache`. All carry `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer` and `X-Content-Type-Options: nosniff`. No `Last-Modified` is sent, since a deletion wouldn't change it.

## R14. Exports (FR-011, FR-058 to FR-064)

**Decision**: `zerver_channelfeed`, `zerver_channelfeeditem` and `zerver_userfeedlinksecret` go in `NON_EXPORTED_TABLES` with a comment giving the reason. Feeds are moved with OPML instead.

**OPML export**: each feed is an `<outline type="rss">` with `text`, `title`, `xmlUrl` (empty for private addresses) and attributes in the namespace `https://zulip.com/ns/channel-feeds`: `channel`, `topic`, `interval`, `authType`, `host`, `privateAddress` and `companyNetwork`. The last is information only.

**OPML import**: up to 1 MB and 1,000 outlines, with the R4 parser settings but `recover=False`. The whole file is validated first and applied in one transaction. Import makes no network requests; feeds are fetched on schedule. Channels are matched by exact name ignoring case among those the importer may post to. Duplicates are found by decrypting the addresses of feeds in the same channel and topic, at most 500 per realm.

## R15. Live updates (FR-035)

**Decision**: Feeds aren't part of `POST /register` state. The two panels load them with `GET /channel_feeds` when opened. A `channel_feeds` event (`add`, `update`, `remove`) is sent to the users who may see the feed: administrators plus users with content access to the channel. A move sends `remove` to those who can see only the old channel.

When someone loses or gains access, **the web app reloads the open panel** on the existing `subscription`, `stream`, `user_group` and `realm_user` role events. The alternative, sending feed events from every code path that changes access (subscriptions, channel privacy, group membership, roles), would touch many subsystems and miss one eventually. The server filters every `GET`, so access is always enforced there.

Events never contain response text or anything beyond the fields of the list API.

## R16. Failure notices (FR-036 to FR-038)

**Decision**: On the third consecutive failure, post a notice and store its ID in `failure_notice_message_id`. At 7 days since `failing_since`, pause with reason `failing` and edit the notice with `do_update_message`. If the notice was deleted or moved to another channel, post a new one. A success clears all three fields.

**Required preparatory fix** (verified): `do_update_message` and `update_message_content` take the realm from `user_profile.realm`. For a cross-realm bot that is the system bot realm, so events and recipients would be computed for the wrong realm. A preparatory commit takes it from `target_message.realm`, which is the same value for all current callers.

A 304 counts as a success. A feed that can't be fetched because of our own state (key missing, feature off, archived channel) doesn't count as failing.

## R17. Analytics (FR-068)

**Decision**: `LoggingCountStat`s on `RealmCount`, all daily: `channel_feed_items_posted::day`, `channel_feed_failures:cause:day` (the subgroup is the number of the cause, because subgroups are limited to 16 characters) and `feed_link_requests:result:day` (`stored`, `not_modified`, `generated`, `unavailable`). Number of feeds is a gauge, `channel_feeds:status:day`, written once a day by `fetch_channel_feeds`. No address, signature or content is recorded. Requests that end in "not found" aren't counted, since they can't be attributed to a user.

## R18. Rate limits (FR-023, FR-057)

**Decision**: New domains in `DEFAULT_RATE_LIMITING_RULES`, which operators can already override:

| Domain | Limit | Reason |
|---|---|---|
| `channel_feed_preview_by_user` | 10 per minute, 60 per hour | A person trying addresses |
| `channel_feed_preview_by_realm` | 30 per minute, 300 per hour | Each preview can hold a Django process for 10 seconds |
| `feed_link_by_user` | 120 per minute | 60 links polled every minute, twice over |
| `feed_link_by_ip` | 1,200 per minute | Offices behind one address, and hosted readers |

The per-IP limit runs before the signature check, the per-user limit after it, so that forged links can't use up a user's allowance. `RateLimitedError` already produces 429 with `Retry-After`; the feed view returns it as plain text. A realm-keyed `RateLimitedObject` subclass is added.

## R19. Replacing the RSS script bot (FR-069)

**Decision**: The `/integrations/rss` page shows a link when the viewer is logged in, may add feeds, and the realm has an active bot that sent a channel message through a client named `ZulipRSS` in the last 30 days. The link opens `#organization/channel-feeds/replace-bot/<bot_id>`. `GET /channel_feeds/rss_bots` returns each such bot with the channel and topic of its recent posts, limited to channels the viewer can read. After saving, the web app offers the existing bot deactivation action to those already allowed to use it.

**Rationale**: the script has no server-side registration, so its client name is the only signal. See Open items.

## R20. Rollout (FR-065, FR-066)

**Decision**: `CHANNEL_FEEDS_ENABLED` (default `True`) turns off the command's claiming, all endpoints and the UI, and makes links "not found". Every plan check goes through `Realm.channel_feeds_available()`: the setting is on and the plan isn't `PLAN_TYPE_LIMITED`. Losing the plan pauses fetching without changing rows. `CHANNEL_FEEDS_MAX_PER_REALM` defaults to 500 and is enforced while holding a lock on the realm row.

## Naming note

The help center and UI already use **channel feed** for the view of all messages in a channel ("Go to channel feed", `channel-feed.mdx`). To avoid two meanings, UI text says **RSS feeds** or **Feeds** and **Add a feed**, and never "channel feed" for a single subscription. The section title **Channel feeds** in Organization settings is required by FR-004 and stays. The product manager should confirm it. Code uses the PRD's `ChannelFeed`.

## Open items

These couldn't be checked from this repository. None blocks the design.

Settled during implementation:

- **RSS script client name (T003)**: the script creates its client with `client="ZulipRSS/" + VERSION`, and the server parses that to the client name `ZulipRSS`, so R19 matches `ZulipRSS`. This was read from the main branch of `python-zulip-api`, because the installed `zulip` package has no `integrations` directory. Client names on a real server weren't checked.
- **Smokescreen's log (T002)**: tested with a local Smokescreen. For plain `http` addresses it logs only `requested_host`: no path, query or credentials. No filter is needed.
- **Smokescreen's refusals (T002)**: for `http`, a refusal is a 407 with an `X-Smokescreen-Error` header, which an upstream's 407 doesn't have. A name that can't be resolved is a 502 with the same header. For `https`, a refusal is a `ProxyError` with "Tunnel connection failed: 407 Request rejected by proxy", and a name that can't be resolved is "502 Bad gateway". `fetch.py` uses these to report `destination_not_permitted`.

| Item | How to settle it | If the assumption is wrong |
|---|---|---|
| Mobile apps show a cross-realm bot in subscriber lists | Test with current releases | Cosmetic; report to the mobile team |
