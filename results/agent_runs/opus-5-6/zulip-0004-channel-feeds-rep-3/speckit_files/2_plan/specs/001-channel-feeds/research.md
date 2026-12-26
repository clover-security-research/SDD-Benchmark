# Research: Channel Feeds

Phase 0 output for [plan.md](./plan.md). Every technical unknown is resolved here. Nobody was available to answer questions; decisions marked **[confirm]** are ones a maintainer should look at before the code is merged.

Paths are relative to the repository root. "Verified" means the statement was checked in this checkout. "To verify" marks the few claims that need a test.

## A. Incoming feeds

### R1. Who posts: a cross-realm system bot

- **Decision**: Add `FEED_BOT` ("Feed Bot", `feed-bot@zulip.com`) to `INTERNAL_BOTS` in `zproject/computed_settings.py`, with a static avatar and an entry in `custom_fetch_user_profile_cross_realm`. Create it on existing servers with a new idempotent `create_internal_bots` management command, run after migrations by `scripts/lib/upgrade-zulip-stage-3`. `get_or_create_feed_bot()` is a fallback when the first feed is saved.
- **Decision (FR-009)**: Allow a cross-realm bot in `bulk_add_subscriptions` and `bulk_remove_subscriptions`. Both assert `user.realm_id == realm.id` today (verified), so subscribing a system bot crashes. Relax each assertion to `user.realm_id == realm.id or is_cross_realm_bot_email(user.delivery_email)`, in its own preparatory commit.
- **Rationale**: Notification Bot and Welcome Bot follow this pattern. A system bot can post in restricted channels, has no API key that an administrator can obtain, and cannot be deactivated or edited by an organization.
- **Consequences**: `access_stream_for_send_message`, `check_stream_access_based_on_can_send_message_group` and `check_for_can_create_topic_group_violation` all return early for cross-realm bots (verified). Bot permissions therefore prove nothing; R5 defines the check on the person. Adding a user in `create_internal_realm` shifts user IDs in the test database, so tests that hardcode IDs need updating.
- **To verify**: subscriber lists, `peer_add`/`peer_remove`, subscriber counts, realm export/import and `do_delete_realm` when a private channel has a Feed Bot subscription. Subscriptions are exported per realm user, so the row should simply be absent from an export.
- **Alternatives considered**: _A realm-internal bot_ (`REALM_INTERNAL_BOTS`, currently empty): satisfies the assertion, but fails restricted posting groups, exposes an API key to administrators, and adds a user per organization. _No subscription_: contradicts FR-009.

### R2. Parsing: `feedparser` for RSS/Atom, pydantic for JSON Feed

- **Decision**: Add `feedparser` to the `prod` group in `pyproject.toml`. Parse JSON Feed 1.0/1.1 with a small pydantic model. Normalize both into one `ParsedFeed`/`ParsedItem` dataclass in `zerver/lib/channel_feeds/parser.py`.
- **Rationale**: RSS 0.9x, 2.0 and Atom differ in dates, namespaces, `xml:base`, XHTML content and encoding; hand-writing that is a long-term burden. `feedparser` has no JSON Feed support in its released version.
- **Safety rules**:
  - Always pass `io.BytesIO(body)`. Given a plain string or bytes, `feedparser.parse` tries it as a URL or a _file path_, so a hostile body could name a local file.
  - Never let it fetch. All network access is in R3/R4.
  - Refuse documents containing entity declarations after decoding to Unicode, before parsing; include UTF-16 fixtures so the check cannot be evaded by encoding.
  - Consider at most 500 items per response. Catch `RecursionError` from deeply nested HTML and treat the item as having no summary.
  - A document with no recognized feed version is "not a feed".
- **Identity**: `sha256` of the first available of `guid`/`id`, link, or title plus date. Duplicates within a response collapse. An item with none of these is skipped.
- **Order**: by date when every item is dated, otherwise document order.
- **Alternatives considered**: `lxml`/`defusedxml` only (no new dependency, but we would own four dialects); Django's `feedgenerator` (writes, does not read).

### R3. Public fetches: `OutgoingSession` through Smokescreen

- **Decision**: `zerver/lib/channel_feeds/fetch.py` uses an `OutgoingSession(role="channel_feeds")` subclass with `trust_env = False`, `stream=True`, `allow_redirects=False` and a manual redirect loop of at most 5 hops.
- **Rationale**: Smokescreen validates the address it connects to, which handles DNS rebinding. This is the "existing outbound request protection" of FR-029.
- **Details**:
  - `trust_env = False` stops `~/.netrc` credentials being attached. It also disables `REQUESTS_CA_BUNDLE`, which Puppet sets for `custom_ca_path` (verified), so the session passes that path as `verify` explicitly.
  - **10-second total**: `requests` timeouts are per socket operation, so a slow drip evades them. Use a monotonic deadline for every hop and read, plus a watchdog that closes the connection at the deadline (covers slow headers).
  - **2 MB after decompression**: send `Accept-Encoding: gzip`, read decoded 64 KB chunks and stop at the limit. Do not trust `Content-Length`.
  - **Redirect credentials**: `Authorization` or the custom header is sent only while the host is unchanged and no hop has gone from `https` to `http`. Once dropped, it is not restored.
  - **Permanent redirect**: the stored address changes only if every hop so far was 301/308, the final response was a valid feed, and FR-013's exceptions do not apply. The new address is classified again (R7).
  - A Smokescreen refusal arrives as a 407 with `X-Smokescreen-Error` for `http` and as `ProxyError` for `https`. Both map to "destination not allowed".
  - In development, `OutgoingSession` uses no proxy (verified). An operator who sets an empty proxy host has likewise turned the protection off; that stays their choice.
- **Alternatives considered**: `httpx` (no benefit and leaves the existing pattern); a proxy-side size limit (not available).

### R4. Company-network fetches: a separate connect-time check

- **Decision**: Company-network hops bypass Smokescreen and use `CompanyNetworkSession` in `zerver/lib/channel_feeds/company_network.py`. Its `urllib3` connection classes override `_new_conn` to resolve the host, check **every** returned address, and connect to a checked IP address. TLS verification and SNI still use the host name. `trust_env = False` is essential, because supervisor sets `HTTP_proxy` for every worker (verified).
- **Refused destinations**, after unwrapping IPv4-mapped, NAT64 and 6to4 IPv6 forms:
  - loopback, link-local, unspecified, multicast and reserved ranges;
  - cloud metadata addresses, including those outside link-local ranges (`fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`);
  - any address belonging to this machine, detected by whether a local socket can bind to it;
  - the resolved hosts of PostgreSQL, memcached, Redis, RabbitMQ, Tornado, KaTeX, Camo, tusd, the outgoing proxy and S3 as configured in settings. LDAP and SMTP hosts are not included, since they often share a machine with intranet sites; operators can add them below;
  - everything in `CHANNEL_FEEDS_COMPANY_NETWORK_DENIED_RANGES`.
- **Public addresses**: if the host resolves only to public addresses, the hop goes through R3, so the mark never becomes a way around the outgoing proxy. If any address in the answer is refused, the whole hop is refused.
- **Redirects**: a different host is fetched under R3 (FR-032). A same-host redirect is checked again.
- **Rationale**: The denial list depends on Django settings and must apply to the connected address. In-process code is unit-testable and works in Docker and multi-host installs.
- **Alternatives considered**: _A second Smokescreen instance with private ranges allowed_: another service for every self-hoster, with a deny list Puppet cannot fully derive. _Asking operators to use `allow_ranges`_: opens those ranges to webhooks and link previews too, and FR-030 rules out per-host configuration. _Checking DNS before `requests` connects_: vulnerable to rebinding.
- **[confirm]** This is the most security-sensitive code in the feature. It needs a dedicated security review.

### R5. Permission checks are on the person

- **Decision**: One module, `zerver/lib/channel_feeds/permissions.py`, answers every authorization question. `check_can_post_feed_to_channel(user, stream, topic)` calls `access_stream_by_id`, then `access_stream_for_send_message(user, stream, forwarder_user_profile=None)`, then `check_for_can_create_topic_group_violation`. For a topic with `{author}` it requires general permission to create topics, because the resulting topics are unknown in advance.
- **Rationale**: FR-004, FR-021, FR-047 and moves share one rule; a second copy would drift. The matrix is in [contracts/permissions.md](./contracts/permissions.md).
- **Channel topics policy**: a channel that only allows the empty topic, or forbids it, restricts the feed's topic. Validate on save and fall back at run time.

### R6. Scheduling: a scheduler process and a queue

- **Decision**:
  1. `manage.py schedule_channel_feeds`, supervised in `zulip-once.conf.template.erb` like `deliver_scheduled_messages`, claims due feeds every 15 seconds with `SELECT … FOR UPDATE SKIP LOCKED`, sets `fetch_lease_expires_at` and publishes `{"channel_feed_id", "lease_token"}`. `--once` and `--feed-id` run a single pass for debugging.
  2. A `channel_feeds` queue worker (`LoopQueueProcessingWorker`) takes a batch, performs network requests in a pool of 8 threads that **never touch the ORM**, and applies results one feed at a time in the main thread.
- **Rationale**: A separate queue keeps slow sites from delaying `embed_links` or outgoing webhooks and gets existing queue monitoring. With one thread, 500 feeds that each time out need 83 minutes; eight threads need about 10, inside the default 15-minute interval. Larger servers can use the existing `channel_feeds_workers` setting.
- **No overlap**: the lease prevents a second claim; a crashed worker's lease expires after 2 minutes. When applying a result, the worker locks the row and discards it if the lease token or `config_version` changed, or the feed is paused.
- **Spreading**: `next_fetch_at` advances by the interval plus or minus 5%. Imported feeds start at a random point within their interval.
- **Saving**: creation sets `next_fetch_at = now` and publishes immediately on commit, so initial items appear within seconds and the web request does no fetching.
- **Alternatives considered**: a cron job (one-minute granularity and no monitoring); a scheduler that fetches directly (cannot scale out).

### R7. Credentials and private addresses

- **Decision**: Encrypt with `cryptography`'s `MultiFernet` (already a dependency). Add `channel_feed_credentials_key` to `AUTOGENERATED_SETTINGS` in `scripts/setup/generate_secrets.py`, which runs on install, upgrade and provision (verified). It is read as `settings.CHANNEL_FEED_CREDENTIALS_KEY`. Derive the Fernet key from the secret with HKDF.
- **Shape**: one `encrypted_secrets` column holds a JSON object with `address`, `username` and `secret`; only the keys in use are present. Public addresses are stored in plain text in `address`.
- **Failure**: `InvalidToken` or a missing key pauses only that feed with `credentials_unreadable`. Without a key, saving a feed that needs one returns an error.
- **Address classification**: private if it has a query string, or a path segment of at least 20 characters mixing letters and digits, a UUID, or a segment of at least 32 hexadecimal characters. A word slug such as `2026-release-notes-for-users` contains hyphen-separated words and is not a token. The person can also mark any address private. Any embedded user information is refused.
- **Write-only everywhere**:
  - Decrypted values live in a pydantic `SecretStr` and only the fetcher unwraps them.
  - Exceptions from `requests` and `urllib3` contain URLs. Catch them at the fetch boundary and raise `FeedFetchError(reason)` with `from None`. Sentry records local variables, so register the scrubbing in the next point as well.
  - Extend `zerver/filters.py` to mask feed parameters, and `add_context` in `zproject/sentry.py` to drop request bodies and query strings for `/channel_feeds` and `/feed/` routes.
  - `write_log_line` logs bodies of 400 responses (verified), so error messages never quote the submitted address.
  - Queue events contain IDs only, because failed events are written to disk and to Sentry (verified).
- **Alternatives considered**: PyNaCl `SecretBox` (equivalent, no key rotation helper); deriving the key from `SECRET_KEY` (rotating that for session reasons would destroy every feed credential).

### R8. Turning items into safe messages

- **Decision**: In `zerver/lib/channel_feeds/render.py`:
  1. Parse HTML with BeautifulSoup; remove scripts, styles, forms and embedded objects; make links absolute against the feed's address; turn links that are not `http`/`https` into text.
  2. Truncate the **parsed tree** to a character budget, then convert with the existing `convert_html_to_markdown`. Reduce the budget and repeat if the Markdown exceeds 1,000 characters. All formatting stays balanced because it is generated after truncation.
  3. Neutralize text nodes, titles, authors, feed names and topics: insert a zero-width space after `@`, after `#` when it precedes `*`, and inside sequences that would start a code fence, spoiler, math block, bold run, `<time:`, or `[text](url)` link. Zulip Markdown has no backslash escaping (documented in `from_html.py`), which is why escaping is not an option.
- **Why every `@`**: Zulip also turns bare email addresses into `mailto:` links, which FR-015 excludes.
- **Verification**: tests assert on the _rendered_ message: no `user-mention`, `user-group-mention` or `topic-mention` elements, no mention flags on any `UserMessage`, and only `http`/`https` links. Property-style tests cover each control sequence in every field.
- **Links to the server itself**: an item linking to `/user_uploads/…` on this server must not cause Feed Bot to claim an attachment. Treat such links as text.
- **Preview**: builds content with the same function and renders it with `render_unsaved_message` with Feed Bot as sender, so preview and posting cannot diverge.
- **Alternatives considered**: `html2text` (GPL and unavailable here); truncating Markdown text and repairing it (fragile).

### R9. Posting once

- **Decision**: In one database transaction: lock the feed, insert `ChannelFeedItem` rows with `ignore_conflicts` against a unique `(feed, item_hash)` constraint, send messages with `do_send_messages`, record message IDs and update feed health. `do_send_messages` is `@transaction.atomic(savepoint=False)` and publishes events on commit (verified), so a crash either posts and records, or does neither.
- **Baseline modes** determine what the first successful fetch does:

  | Mode           | When set           | Behavior                                                                                    |
  | -------------- | ------------------ | ------------------------------------------------------------------------------------------- |
  | `post_newest`  | Feed created       | Post the 3 newest, remember the rest                                                        |
  | `remember_all` | Imported from OPML | Remember all, post none                                                                     |
  | `skip_old`     | Address changed    | Remember unrecognized items that are undated or no newer than the last success; post others |
  | `none`         | Normal running     | Post unrecognized items, newest 10, plus one "and N more"                                   |

- **If sending is refused** (for example, a topics policy changed): `internal_prep_stream_message` returns `None` after logging. Roll back so items are not lost, and count a failure with cause `cannot_post`.
- **Growth**: `last_seen_at` is refreshed at most daily per item. Items absent from a healthy feed for 180 days are deleted. A deleted item that reappears later could be reposted; at 180 days that is an accepted trade-off.
- `message_id` is a plain integer without a foreign key, because retention moves messages with raw SQL and only handles models it knows (verified).

### R10. Failures and notices

- **Decision**: `consecutive_failures`, `failing_since` and `notice_message_id` on the feed. The third failure sends one notice; at 7 days the feed is paused and the notice edited through `build_message_edit_request` and `do_update_message`. A deleted notice is replaced by one new message when pausing. A success clears all three fields.
- **Notice topic**: the feed's topic with `{author}` empty; if nothing remains, the feed's name.
- **Reasons** are an enum mapped to translated plain language in the organization's default language. Free text from exceptions is never stored or shown.
- **Response excerpt**: only when the feed has no authentication, no private address and no company-network mark; at most 500 characters in a fence from `get_unused_fence`.

## B. Feed links

### R11. Path, narrow and signature

- **Decision**: The server builds the path from a validated narrow with `zerver/lib/url_encoding.py`, and parses it with the operand logic of `parse_narrow_url`, refactored to accept a path as well as a URL fragment. Examples: `channel/12-infra/topic/deploys/with/4821`, `is/mentioned`, `is/starred`, `dm/9,15-dm`, `search/outage`, `in/home` (combined feed).
- **Extension parsing is unambiguous**: `encode_hash_component` encodes `.` as `.2E` (verified), so a literal `.atom` can only be the suffix.
- **Signature**: `hmac.new(secret, f"{user_id}:{narrow_path}", sha256)` in hex, compared with `hmac.compare_digest`. The format is not signed, so one signature serves `.atom` and `.json`; that grants nothing extra.
- **`near`** is removed when copying, as a feed has no scroll position. Channel and user operands always use IDs, so renames do not matter.
- **Views offered**: everything the message list can show. Inbox, Recent conversations, Drafts and similar screens list conversations, not messages, and have no narrow, so they offer no link. **[confirm]**

### R12. Topic links use the `with` operator

- **Decision**: Copying a topic link adds `with/<newest accessible message ID in the topic>`.
- **Rationale**: `update_narrow_terms_containing_with_operator` already does what FR-039 asks (verified): it follows an accessible message to its current conversation, and falls back to the original channel and topic if the message is gone or inaccessible.

### R13. Access is decided by running the real query on every request

- **Decision**: `zerver/lib/feed_links.py` handles each request in this order:
  1. Check `CHANNEL_FEEDS_ENABLED`, organization, user, active state and signature. Every failure gives the same 404. For an unknown user, compute an HMAC against a dummy secret so timing is similar.
  2. Reactivate a soft-deactivated user with `reactivate_user_if_soft_deactivated`. Someone who reads only through a feed reader is soft-deactivated after a period of inactivity and would otherwise silently miss mentions, direct messages and private-channel messages, which depend on `UserMessage` rows.
  3. Resolve the narrow **as that user** and call `clean_narrow_for_message_fetch` and `fetch_messages` for the 50 newest message IDs, in the same repeatable-read transaction pattern as `get_messages_backend`.
  4. Compute a fingerprint of the result, then answer 304, from cache, or by building.
- **Rationale**: `fetch_messages` already applies membership, protected history, guest restrictions, plan history limits (`first_visible_message_id`) and personal flags. Reusing it is the only way to keep SC-004 true as those rules evolve.
- **Lost access**: `access_narrow` returning `False`, and any `JsonableError` from resolving a _validly signed_ narrow (deleted channel, unavailable user), give a valid empty feed titled only "Zulip feed".
- **Alternatives considered**: a separate access check followed by cached content (two sources of truth, and it misses per-message rules such as protected history).

### R14. Caching by fingerprint

- **Decision**: The fingerprint is a SHA-256 over the format, organization ID and URL, feed title, language, and for each message: ID, last edit time, a hash of `rendered_content`, channel, topic, sender ID, sender name, avatar version and whether the viewer may see the sender. It is the weak ETag and the memcached key for the finished document, with a 5-minute expiry. For all narrows except a plain channel or topic, the owner's user ID is part of the key.
- **Rationale**: Sharing follows from entitlement: two readers share an entry only if the server has just determined, for each, the same messages with the same visible details. FR-037 and FR-044 stop conflicting, and SC-008 is reachable even for a reader that polls every 15 minutes, because an unchanged feed is a 304 however long ago it was built. Edits and deletions show on the next request, better than the required 5 minutes.
- **Cost**: two indexed queries limited to 50 rows per request. One channel with 500 readers polling every 5 minutes is under 2 requests per second.
- **Headers**: personal feeds send `Cache-Control: private, no-cache` and `X-Robots-Tag: noindex`; unsigned feeds send `Cache-Control: no-cache`, so that turning off web-public access takes effect at once.
- **No self link in personal feeds**: Atom `rel="self"` and JSON `feed_url` would put one user's signature into a shared document. Unsigned feeds include them.
- **Alternatives considered**: caching by path and format (leaks, as noted in the specification); caching the message ID list for 5 minutes (serves removed access).

### R15. Building the documents

- **Decision**: Subclass `django.utils.feedgenerator.Atom1Feed` for Atom, with full HTML content instead of a summary, and build JSON Feed with `orjson`. Use `messages_for_ids` for content and sender details. Make links absolute with `relative_to_full_url` from `email_notifications.py`, moved to a shared module, which already replaces inline uploads with links (verified). Remove characters that XML 1.0 forbids.
- **Hidden users**: `messages_for_ids` sets `can_access_sender` and replaces inaccessible senders exactly as in the app (verified).
- **Identifiers**: item `id` is the permanent message URL using the message ID only, so a topic move does not make a reader show the item twice. The visible link uses `message_link_url` and may change.

### R16. Unsigned links

- **Decision**: No `u` or `sig` means web-public. Accept only a channel, or a channel and topic (with `with`). Check `realm.allow_web_public_streams_access()` and `access_web_public_stream` for the channel **before and after** resolving `with`, and run the query with `is_web_public_query=True`. Every failure is the common 404.
- **Rationale**: `is_web_public_narrow` only recognizes `channels:web-public` (verified), as the specification warned. A request with only one of `u` and `sig` is a bad signature, not a public request.

### R17. Secret storage and reset

- **Decision**: `FeedLinkSecret`, one-to-one with the user, 32 random bytes, created when the first link is copied. Reset replaces the value and writes an audit entry. It is never cached, so reset is immediate.
- **Rationale**: A column on `UserProfile` would flow into its caches and exports. The table is added to `NON_EXPORTED_TABLES`.

### R18. Rate limits

| Domain                         | Key                            | Default                    |
| ------------------------------ | ------------------------------ | -------------------------- |
| `channel_feed_preview_by_user` | User                           | 10 per minute, 60 per hour |
| `channel_feed_create_by_user`  | User                           | 20 per hour                |
| `feed_link_by_user`            | Link owner, valid signature    | 300 per minute             |
| `feed_link_public_by_ip`       | IP address, unsigned links     | 300 per minute             |
| `feed_link_invalid_by_ip`      | IP address, invalid links only | 100 per minute             |

- **Rationale**: Hosted readers fetch many people's feeds from a few addresses, so valid requests must not share an IP bucket. 300 per minute allows hundreds of links polled every minute. Unsigned links get their own, higher per-address limit than `api_by_ip` for the same reason.
- A user may run one preview at a time, using a short cache lock, since a preview can hold a uWSGI process for 10 seconds. Each imported file counts as one creation; entries are bounded separately.

### R19. Keeping signatures out of logs

- Django logs `request.path`, without the query string (verified). nginx logs `$request`, which **includes** it (verified). Add a `location /feed/` block to `zulip-include-frontend/app` with a log format that omits the query string and Referer, and `error_log … crit`, because upstream errors log the full request line.
- Search terms and topic names are in the path. Log it as `/feed/[redacted]` in both places and use the existing `log_data["extra"]` operator summary (`[is:mentioned]`) for debugging.
- Operators behind their own reverse proxy must configure their own logs; say so in the documentation.

## C. Cross-cutting

### R20. Settings and gating

| Setting                                       | Default | Purpose                                                                |
| --------------------------------------------- | ------- | ---------------------------------------------------------------------- |
| `CHANNEL_FEEDS_ENABLED`                       | `True`  | Server-wide switch (FR-050)                                            |
| `CHANNEL_FEEDS_MAX_PER_REALM`                 | `500`   | FR-010; matches the SC-007 scale                                       |
| `CHANNEL_FEEDS_COMPANY_NETWORK_SUBDOMAINS`    | `[]`    | Organizations permitted company-network feeds; `""` is the root domain |
| `CHANNEL_FEEDS_COMPANY_NETWORK_DENIED_RANGES` | `[]`    | Extra exclusions (FR-031)                                              |

- **Company network**: a helper requires the subdomain to be listed **and** `realm.plan_type == PLAN_TYPE_SELF_HOSTED` **and** not `CORPORATE_ENABLED`, so a mistaken setting on Zulip Cloud has no effect. A settings file, rather than a database field, keeps this with the person who controls the server. Tests override `CORPORATE_ENABLED`.
- **Plan**: `realm.can_use_channel_feeds()` is false only for `PLAN_TYPE_LIMITED`. The scheduler filters on it. Existing personal links keep working after a downgrade; copying new ones does not.

### R21. Organization permission

- **Decision**: `Realm.can_add_feeds_group`, a `GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False, default_group_name=SystemGroups.MEMBERS)`, with the three-step migration used by migrations 0656–0658. Check it with `user_profile.has_permission`.
- Follow `docs/subsystems/schema-migrations.md`: the previous release must still be able to insert `Realm` rows, so the non-null step needs a deferral or a separate deploy. **[confirm]**

### R22. Events and who receives them

- **Decision**: A `channel_feed` event with `add`, `update` and `remove`, sent only to `can_access_stream_metadata_user_ids(stream)`. A move computes old and new audiences: `remove` to those who lost sight of it, `add` to those who gained it, `update` to the rest.
- Feeds are **not** in the `register` response; the panel requests them when opened. This avoids growing every page load. The web app discards its copies when a channel is removed.
- Metadata access, not content access, is right here, because administrators must be able to manage every feed (FR-020).

### R23. Export, import and data export

- OPML 2.0 with `zulip:`-namespaced attributes. Read with `defusedxml.ElementTree`, already used in `video_calls.py`, with DTDs forbidden. Limits: 1 MB, 500 entries, 5 levels of nesting.
- `zerver_channelfeed`, `zerver_channelfeeditem` and `zerver_feedlinksecret` go in `NON_EXPORTED_TABLES` with an explanation. An organization data export therefore cannot leak feed secrets; OPML is the supported way to move feeds.

### R24. Measurement

- New `CountStat`s in `analytics/lib/counts.py`: active feeds per organization (query), `channel_feed_items_posted::day`, `channel_feed_fetch_failures:cause:day`, and `feed_link_requests:cache_status:day` with subgroups `not_modified`, `hit` and `built`. SC-008 is the first two divided by all three. None records an address or a user.

### R25. Interface

- **Channel menu**: "Add a feed" and "Copy feed link" in `left_sidebar_stream_actions_popover.hbs`. **Topic and starred menus**: "Copy feed link".
- **Mentions, direct messages, search and other narrows have no menu today**, so add one icon button to `message_view_header.hbs`. It appears for every message view and is one place to learn. **[confirm]**
- **Copy dialog**: format (Atom or JSON Feed), the warning that anyone with the link can read the view, and for web-public channels a choice between the public and personal link.
- **Channel settings**: a "Feeds" tab beside General, Personal, Subscribers and Permissions (`stream_edit_toggler.ts`). **Organization settings → Channel feeds** and **Personal settings → Feeds** are new sections.
- **Wording**: the in-app view is already called "channel feed" ("Go to channel feed" sits in the same menu). Use "Feeds", "Add a feed" and "Copy feed link", and cross-link the help pages.

### R26. Replacing `zulip_rss`

- **Decision**: Find active bots with a `UserActivity` row in the past 30 days for the `ZulipRSS` client, then use each bot's newest channel message (existing realm, sender and recipient index) to prefill channel and topic. Show only bots whose channel the requester can access.
- The script identifies itself as `ZulipRSS/0.9` (verified in the installed `zulip` package), which `parse_user_agent` reduces to `ZulipRSS`.
- The callout goes in the integration page's template, not in `rss/doc.md`, which is generated from the `zulip` package. "Deactivate bot" uses the existing endpoint and appears only for someone allowed to use it.

### R27. Documentation

- API: `zerver/openapi/zulip.yaml` for every endpoint and event, one `api_docs/unmerged.d/ZF-*.md` entry per API commit made with `tools/create-api-changelog`, and `API_FEATURE_LEVEL` left alone.
- Help center: new articles on adding and maintaining feeds, following Zulip in a feed reader, moving feeds between organizations, and company-network feeds; updates to `channel-feed.mdx` to distinguish the terms. Self-hosting documentation covers the settings, the secret, worker count and proxy logs.
