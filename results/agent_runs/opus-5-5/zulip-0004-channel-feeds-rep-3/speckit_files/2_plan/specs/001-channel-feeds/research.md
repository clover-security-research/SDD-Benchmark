# Research: Channel Feeds

**Feature**: `001-channel-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Each unknown from the plan's Technical Context is
settled below with a decision, the rationale, and the alternatives that were considered.
Everything is grounded in the code already in this repository; file references use paths
relative to the repository root.

---

## R1. Where the Feed Bot comes from

**Decision**: The Feed Bot is a **per-organization system bot** (`feed-bot@<INTERNAL_BOT_DOMAIN>`,
full name "Feed Bot", `bot_type=DEFAULT_BOT`, `bot_owner` = itself). It follows the pattern of
`setup_realm_internal_bots` in `zerver/actions/create_realm.py`, but it is created **lazily** by a
new `get_or_create_feed_bot(realm)` the first time a feed is saved in that organization. It is
not added to `settings.REALM_INTERNAL_BOTS`, so organizations that never use feeds don't get an
extra bot. Feed messages are sent through `internal_prep_stream_message`/`check_message` with
`skip_stream_access_check=True`. That flag already exists in `zerver/actions/message_send.py`.
The feed pipeline performs its own checks before it sends: the channel isn't archived, and the
bot is subscribed if the channel is private.

**Rationale**:
- FR-006 and the "Private target channel" edge case require the bot to be *subscribed* to private
  channels, and the feed to be paused when it's unsubscribed. Cross-realm bots (`INTERNAL_BOTS`,
  for example Notification Bot) can't be subscribed in another organization:
  `bulk_add_subscriptions` asserts `user.realm_id == realm.id`.
- The spec says that Feed Bot posts bypass the channel's *Who can post* group, because FR-005
  enforces the saving user's posting permission instead. `skip_stream_access_check` is the
  existing, greppable way to express that. The bypass is used only from
  `zerver/lib/channel_feeds/posting.py`.
- A real organization user can be muted, shows up in the user list with a recognizable name, and
  is exported and imported with the organization like any other bot.

**Alternatives considered**:
- *Cross-realm bot in `INTERNAL_BOTS`*: no per-organization setup is needed, but FR-006 can't be
  satisfied and the "unsubscribed → paused" edge case becomes meaningless. Rejected.
- *Adding it to `REALM_INTERNAL_BOTS`*: this creates a bot in every organization, including
  Zulip Cloud Free organizations, which can't use the feature. Existing organizations would also
  need `create_realm_internal_bots`, which upgrades don't run automatically. Rejected in favor of
  lazy creation.
- *Using each feed's creator as the sender*: this violates FR-014, because posts would depend on
  a person's account.

---

## R2. Scheduling and running fetches

**Decision**: Use two pieces of existing infrastructure.
1. A **scheduler daemon**, the management command `run_channel_feeds`. It runs under supervisor in
   `zulip-once.conf` next to `deliver_scheduled_messages` and is modelled on it. Each tick (every
   15 s) it selects due feeds (`paused=False AND next_fetch_at <= now()`) using
   `SELECT … FOR UPDATE SKIP LOCKED` in batches. For each feed it sets
   `next_fetch_at = now() + interval`, then enqueues `{"feed_id": …}` to a new RabbitMQ queue,
   `channel_feeds`.
2. A **queue worker**, `ChannelFeedsWorker`, in `zerver/worker/channel_feeds.py` with
   `@assign_queue("channel_feeds")`. It performs a single fetch → parse → post → state update
   for each event. It's registered in `puppet/zulip/manifests/app_frontend_base.pp` and
   `scripts/lib/check_rabbitmq_queue.py` in the same way as `embed_links`. Several worker
   processes can run in parallel.

**Rationale**: 500 feeds at a 5-minute interval comes to about 1.7 fetches/s, and each fetch can
take up to 10 s, so a single sequential loop can't keep up (SC-002, SC-006). The queue spreads
network-bound work across worker processes and keeps it off the request path. Setting
`next_fetch_at` before enqueueing makes double-enqueueing impossible. If a worker crashes, the
feed is retried at its next interval. A worker re-checks `paused` and the server-wide switch
before fetching, so pause and delete take effect immediately.

**Alternatives considered**: Cron, every minute: its granularity is too coarse, and long runs
overlap. Scheduling everything with `deferred_work`: that mixes slow network I/O into a shared
queue that other features depend on. Celery isn't used in Zulip.

---

## R3. Fetching from the public internet safely (FR-009, FR-015, FR-016)

**Decision**: Public feeds are fetched with a new `ChannelFeedSession(OutgoingSession)`
(`role="channel_feed"`, `timeout=10`) in `zerver/lib/channel_feeds/fetch.py`. In production it
goes through the **Smokescreen** proxy, which already enforces "public internet only", together
with any operator exceptions (`zerver/lib/outgoing_http.py`, `puppet/zulip/manifests/smokescreen.pp`).
`allow_redirects=False` is set, and redirects are followed **manually**, at most 5. That way every
hop goes back through the same session (and Smokescreen), and the code can:
- strip `Authorization` and the custom header-token header whenever the next hop's origin
  (scheme, host, port) differs from the configured address's origin (FR-016);
- record whether *every* hop was a 301/308, so the stored address is updated only when the whole
  chain was permanent;
- enforce the "same host only" rule for company-network feeds (R4).

The body is read with `stream=True` and `iter_content`, and reading stops with a "response too
large" status once it passes 2 MB. Conditional headers (`If-None-Match`, `If-Modified-Since`) are
sent from the stored validators. Preview uses exactly the same function, `fetch_feed()`
(FR-004).

**Rationale**: This reuses the server's existing outbound protections, as FR-015 requires, rather
than reimplementing IP filtering for the common case. Automatic redirect following in `requests`
would forward headers we set explicitly, such as a custom token header, to other origins.

**Alternatives considered**: Letting `feedparser` fetch URLs itself: this bypasses Smokescreen,
the size limit and the credential rules. Rejected outright. Using `requests`' automatic
redirects with `rebuild_auth`: that only strips `Authorization`, not custom headers.

**Development note**: `OutgoingSession` has no proxy in development (`settings.DEVELOPMENT`), so
tests mock HTTP with `responses`, as existing outgoing-webhook tests do. The quickstart uses a
local fixture server for manual checks.

---

## R4. Company-network feeds (FR-027, FR-028)

**Decision**: There's a new server setting, `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` (default
`False` in `zproject/default_settings.py`, and never set on Zulip Cloud). Marked feeds are fetched
**without the proxy** (`proxies={}` is passed explicitly), through a custom
`CompanyNetworkHTTPAdapter`. The adapter:
1. resolves the host with `socket.getaddrinfo`;
2. rejects any address where `ipaddress.ip_address(...)` is loopback, link-local (including
   `169.254.169.254` and `fd00:ec2::254`), unspecified, multicast or reserved, or is in
   `settings.CHANNEL_FEEDS_COMPANY_NETWORK_DENY_RANGES`. That setting defaults to the server's
   own internal service addresses: the configured memcached, RabbitMQ, Redis, PostgreSQL and
   Smokescreen hosts, resolved at startup;
3. **pins** the connection to the vetted IP. It connects to that IP while keeping the original
   `Host` header and the TLS SNI/hostname check, using a `PoolManager` subclass with
   `server_hostname`/`assert_hostname`. This closes the DNS-rebinding gap: the address that's
   checked is the address that's connected to.

Redirects for marked feeds are refused unless the next hop has the same host as the stored
address (FR-027). Only owners and administrators (`user_profile.is_realm_admin`) can set
`is_company_network=True`, and only while the server setting is on. Any other user setting it,
or the API when the setting is off, gets a `JsonableError`. When a non-administrator changes the
host, the mark is cleared, and an audit log entry records `is_company_network: True → False`
(FR-028).

**Rationale**: The spec requires the check to be made "against the actual address connected to".
Smokescreen can't express "private allowed but loopback and metadata denied" for one role only:
its ACLs are per-role *domain* lists, and its IP ranges are global.

**Alternatives considered**: A second Smokescreen instance with a different deny list: that
needs operator Puppet changes and more processes. Rejected for beta. Validating the IP and then
letting `requests` resolve DNS again: this is vulnerable to DNS rebinding. Rejected.

---

## R5. Parsing RSS, Atom and JSON Feed (FR-001)

**Decision**: Add the **`feedparser`** dependency (`pyproject.toml` and `uv.lock`, through the
usual `uv add` flow) for RSS 0.9x/1.0/2.0 and Atom. JSON Feed 1.0/1.1 gets a small Pydantic model
in `zerver/lib/channel_feeds/parse.py`, parsed with `orjson`, which is already a dependency.
Before XML bytes reach feedparser, they're checked with
`defusedxml.ElementTree.fromstring(..., forbid_dtd=False, forbid_entities=True,
forbid_external=True)`. `defusedxml` is already a dependency. feedparser is only ever given
bytes, never a URL. Content type is detected from `Content-Type` and then from the first
non-whitespace byte (`{` means JSON). Both parsers produce one internal type,
`ParsedFeed(title, site_url, items: list[ParsedItem])`, where
`ParsedItem(identity, title, link, author, published, summary_html)`.

Item identity (FR-001): `guid`/`id` if present, otherwise `link`, otherwise
`"sha256:" + sha256(title + "\0" + summary)`. The result is truncated to 255 characters and then
hashed with SHA-256, giving a fixed 64-character `item_key` for the unique index.

**Rationale**: feedparser is the mature, widely packaged Python library that handles the many
broken real-world RSS and Atom variants, including date formats, RDF and namespaces. Writing our
own XML feed parser would be a long-tail bug source. Its HTML sanitizer is irrelevant here,
because we convert HTML to Markdown ourselves and Zulip's Markdown processor escapes raw HTML.

**Alternatives considered**: A hand-written parser on `lxml` or `defusedxml`: more code and more
edge cases. Rejected. `atoma`: unmaintained. Rejected.

---

## R6. Rendering items and neutralizing feed content (FR-010, FR-011, FR-012)

**Decision**: `zerver/lib/channel_feeds/render.py` builds the message content:

```
**[<title>](<link>)**
*<author> · <YYYY-MM-DD HH:MM> UTC*

<summary as Markdown, truncated at 1,000 characters with "…">
```

- HTML summaries are converted with **`markdownify`**, which is already a dependency. Images
  become links, and scripts and styles are dropped.
- Every feed-derived string goes through `neutralize_feed_text()`. It backslash-escapes the
  Markdown characters that could start Zulip-specific syntax: `@` followed by `*`/`_`, the
  `#**…**` channel links, `:emoji:` is left alone, and `/` at the start of a line. Titles and
  authors are fully Markdown-escaped, because they're inline. Raw HTML is already displayed as
  text by Zulip's Markdown.
- **Defense in depth**: after `render_message_markdown`, if the `MessageRenderingResult` reports
  any `mentions_user_ids`, `mentions_user_group_ids`, a wildcard mention or `widget_content`,
  the item falls back to a plain code block containing only the title and link. That case is
  logged. Messages are also sent with `disable_external_notifications=True` and
  `no_previews=False` (link previews are allowed).
- Widgets can't trigger, because content always starts with `**[`, and widgets
  (`zerver/lib/widget.py`) only trigger on a leading `/poll` or `/todo`.
- When there are more than 10 new items, the oldest 10 are posted in publication order, then one
  message: "…and N more new items on [site](url)." (FR-012).
- Topic templates: `{feed}` and `{author}` are substituted, control characters stripped,
  `truncate_topic(…)` applied using `MAX_TOPIC_NAME_LENGTH`, and the result falls back to the
  feed name if it's empty.

**Rationale**: Escaping alone is fragile against future Markdown syntax, so checking the actual
rendering result guarantees the FR-011 invariant without relying on the escaping being complete.

**Alternatives considered**: Posting all feed content inside a code block: safe, but contradicts
FR-010's formatted output. Rejected. A new "no mentions" mode in the Markdown processor: a
broader change to a core subsystem, which isn't needed. Rejected.

---

## R7. Credential encryption (FR-016, FR-024, FR-025, FR-042)

**Decision**: There's a new secret, `channel_feeds_credentials_key`. It's 32 random bytes,
base64-encoded, added to `scripts/setup/generate_secrets.py` so new installations get one, and
read with `get_secret()` in `zproject/computed_settings.py` as
`CHANNEL_FEEDS_CREDENTIALS_KEY`. Secrets are encrypted with **AES-256-GCM** (`cryptography`'s
`AESGCM`, already used in `zerver/views/auth.py`). Each value gets a random 12-byte nonce, and
the feed's ID and the field name are the associated data. Stored format:
`v1:<base64(nonce|ciphertext)>`. Decryption happens only in `fetch_feed()`, just before the
request. A decryption failure gives the status `credentials_unreadable` and sends nothing. If
the key is unset, any create or edit with `auth_type != "none"` fails with "Feed authentication
is not configured on this server." (FR-025). Existing installations get the key by running
`generate_secrets.py`, which only adds secrets that are missing and is already run on upgrade.

**Rationale**: Uses a library that's already in use; AEAD with associated data stops ciphertexts
being moved between feeds.

**Alternatives considered**: Fernet: also fine, but AESGCM is what the codebase already uses.
Storing credentials in plaintext: violates the spec's intent (SC-005). Rejected.

---

## R8. Feed links: URL, signature and access (FR-031 – FR-035, FR-037)

**Decision**:
- **Route**: `re_path(r"^feed/(?P<narrow_path>.+)\.(?P<fmt>atom|json)$", channel_feed_link)` in
  `zproject/urls.py`, outside the authenticated API, as a plain Django view in the style of
  `zerver/views/unsubscribe.py`. The realm comes from the subdomain (`get_valid_realm_from_request`).
- **Signature**: `sig = base64url(HMAC-SHA256(user.feed_link_secret, f"{realm.id}:{user.id}:{narrow_path}"))[:32]`.
  The secret is a new 32-byte `UserProfile.feed_link_secret` field, generated lazily and
  regenerated by **Reset my feed links**. Comparison uses `hmac.compare_digest`. A missing user,
  wrong realm, deactivated user or realm, bad `sig`, `realm.enable_feed_links=False` or
  `settings.CHANNEL_FEEDS_ENABLED=False` all give the **same** 404 page.
- **Narrow parsing**: `narrow_path` is turned into `NarrowParameter`s with the existing
  `parse_narrow_url()` (`zerver/lib/url_decoding.py`, which mirrors the web app's `hash_util`).
  `/feed/` links accept only the operators `channel`, `topic`, `with`, `is`
  (`mentioned`/`starred`/`dm`), `dm`, `dm-including`, `sender` and `search`. Anything else is a
  404.
- **Topic links follow moves**: the web app emits topic links with a `with/<message_id>` term,
  like current topic permalinks, and the server resolves them with the existing
  `update_narrow_terms_containing_with_operator()`. Channel links use the channel ID, so renames
  don't matter.
- **Messages**: `fetch_messages(narrow=…, user_profile=user, realm=…, is_web_public_query=False,
  anchor_info=newest, num_before=50, num_after=0)` (`zerver/lib/narrow.py`) runs in the same
  read-only repeatable-read transaction pattern as `get_messages_backend`. `access_narrow()`
  returning `False`, or a channel or user that no longer exists, produces a valid feed with a
  single informational entry, "You no longer have access to this view." (FR-034). That entry has
  a stable ID per narrow, so readers don't duplicate it.
- **Unsigned (web-public) links**: no `u`/`sig`. Served only if
  `realm.allow_web_public_streams_access()` is true and the narrow passes
  `is_web_public_narrow()`/`is_spectator_compatible()` after
  `clean_narrow_for_web_public_api()`, exactly as for unauthenticated `GET /messages`.
  Otherwise 404.

**Rationale**: This reuses the single source of truth for message visibility (`fetch_messages` →
`access_narrow` → `NarrowBuilder`), so feed links can't drift from the app's access rules
(FR-033). The per-user secret plus the organization switch gives the three revocation paths in
FR-035.

**Alternatives considered**: Per-link tokens stored in the database: this allows per-link
revocation, but the spec only asks for "reset all". It also adds a table. Rejected. Signing
with `SECRET_KEY`: links couldn't be reset per user. Rejected.

---

## R9. Feed-link caching and 304s (FR-038, SC-006, SC-007)

**Decision**: Use two layers, both **after** the per-request access check.
1. **Message ID cache**: the result of the visibility query, an ordered list of up to 50 message
   IDs plus `max(last_edit_time)`, is cached in memcached for 300 s. For channel and topic
   narrows, where every reader with access sees the same set, the key is
   `feedlink:{realm_id}:{normalized_narrow}:{history_bucket}`. `history_bucket` separates
   readers whose protected history limits what they see: the bucket is the first message ID the
   reader can see when `history_public_to_subscribers=False`, and `"full"` otherwise. Personal
   narrows (`is:*`, `dm`, `search`, `sender`) always include `user_id` in the key, so they're
   **never shared** (FR-033).
2. **Document cache**: the rendered Atom or JSON bytes for a given
   `(message-ID list hash, format, email-visibility bucket)` are cached for 300 s, so 500 readers
   cause at most one render per 5 minutes.

`ETag` = `"W/" + sha256(document)[:32]`. `If-None-Match` is honored with a 304 before the body is
rendered whenever the ETag can be derived from the cached ID-list hash. `Cache-Control: private,
max-age=300` is sent for signed links and `public, max-age=300` for unsigned ones. Deletions or
edits show up after at most 300 s (SC-007). Access is never cached (SC-007: "loss of access takes
effect on the very next request").

**Alternatives considered**: Caching by narrow and format only, as the PRD suggested: this leaks
personal views and protected history between users. Rejected; see the spec's assumptions.
Invalidating on every message edit: complex, and not needed for a 5-minute freshness target.

---

## R10. Feed document generation

**Decision**: Atom is built with **`lxml.etree`** (already a dependency), so escaping is always
correct. JSON Feed 1.1 is built from a `TypedDict` and serialized with `orjson`. Each entry
contains:
- `id`: `tag:<realm host>,2026:message/<message_id>`;
- `title`: `<sender>` for DMs, or `#channel > topic` for channel messages;
- the rendered HTML as content, with relative URLs made absolute against `realm.url`, and
  `/user_uploads/` links left as links that still require a login;
- the sender's name and avatar (`get_avatar_field` with `client_gravatar=False`, respecting
  `email_address_visibility` the same way as `finalize_payload` in `zerver/lib/message.py`);
- the timestamp;
- a permalink from `message_link_url()` in `zerver/lib/url_encoding.py`.

`Content-Type` is `application/atom+xml; charset=utf-8` or `application/feed+json`.

---

## R11. Permissions and settings (FR-003, FR-018 – FR-021, FR-039, FR-042)

**Decision**:
- `Realm.can_add_channel_feeds_group`: a new `GroupPermissionSetting` with
  `allow_everyone_group=False`, `allow_nobody_group=True`, default `SystemGroups.MEMBERS`,
  following `can_create_bots_group` in `zerver/models/realms.py`.
- `Realm.enable_feed_links`: a `BooleanField(default=True)` added to `Realm.property_types`,
  editable by administrators through `PATCH /realm`.
- `Realm` plan gating: the feature is unavailable when `realm.plan_type == PLAN_TYPE_LIMITED` on
  Zulip Cloud (`settings.CORPORATE_ENABLED`), checked in one helper,
  `channel_feeds_enabled_for_realm(realm)`.
- Server settings (`zproject/default_settings.py`): `CHANNEL_FEEDS_ENABLED = True`,
  `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK = False`, `CHANNEL_FEEDS_COMPANY_NETWORK_DENY_RANGES = []`.
  The secret is covered in R7. They're documented in `zproject/prod_settings_template.py`.
- One access helper, `access_channel_feed_for_maintenance(user, feed_id)`, in
  `zerver/lib/channel_feeds/access.py`, implements FR-021. It allows owners and administrators;
  the creator, if they can still access the channel *and* post in it; and subscribers who are in
  `can_add_channel_feeds_group` and can post in the channel. Listing uses
  `access_stream_by_id(..., require_content_access=False)`. A feed the user can't see raises the
  same "Invalid feed ID" error as a missing feed, so feed existence doesn't leak.
- "Can post" means calling `access_stream_for_send_message(user, stream, forwarder_user_profile=None)`,
  so FR-005 and FR-021 use exactly the logic that applies when sending messages.

---

## R12. Health notices and auto-pause (FR-013)

**Decision**: `ChannelFeed` stores `consecutive_failures`, `first_failure_at` and
`health_notice_message` (FK to `Message`, nullable). On the 3rd consecutive failure, the Feed Bot
posts one notice. The body excerpt goes inside a ```` ```text ```` code fence (plain text, FR-013),
with fence characters escaped. If `now - first_failure_at >= 7 days` and the fetch failed, the
feed is set to `paused=True` with `pause_reason="failing"`. The notice is edited with
`do_update_message`, acting as the Feed Bot, to add "This feed has been paused…how to resume",
and a `CHANNEL_FEED_AUTO_PAUSED` audit log entry is written. A success resets the counters and
clears `health_notice_message`, so a later run of failures posts a new notice.

---

## R13. Audit log (FR-026)

**Decision**: New `AuditLogEventType` values in a new range (`zerver/models/realm_audit_logs.py`):
`CHANNEL_FEED_CREATED = 1101`, `CHANNEL_FEED_UPDATED = 1102`, `CHANNEL_FEED_DELETED = 1103`,
`CHANNEL_FEED_COMPANY_NETWORK_CHANGED = 1104`, `CHANNEL_FEED_ADDRESS_REDIRECTED = 1105`,
`CHANNEL_FEED_AUTO_PAUSED = 1106` and `USER_FEED_LINKS_RESET = 1107`. `extra_data` holds
`{"feed_id", "changed_fields": [...]}` plus old and new values for **non-secret** fields only.
Secrets are represented by `"credentials_changed": true`. `modified_stream` is the feed's
channel.

---

## R14. Real-time events (FR-018)

**Decision**: New event type `channel_feed` with ops `add`, `update` and `remove`, following
`navigation_view` and `channel_folder` in `zerver/lib/event_types.py`, `zerver/lib/events.py` and
`zerver/lib/event_schema.py`. Events go to `can_access_stream_metadata_user_ids(stream)`
(`zerver/lib/stream_subscription.py`/`zerver/lib/streams.py`), the same audience that can list
the channel's feeds. When a feed moves channel, users who lose sight of it get `remove`, and
users who gain it get `add`. Payloads use the same serializer as the API, so `url` is present
only for users who can maintain the feed (FR-019). This means per-recipient payloads, sent in
two batches. Credentials are never included. `fetch_initial_state_data` does **not** include
feeds. Clients fetch `GET /channel_feeds?channel_id=` when they open the panel, which keeps
`/register` lean.

---

## R15. Web UI placement

**Decision**:
- **View menu**: there's no generic "⋮" menu in the message view header today
  (`web/templates/message_view_header.hbs`). We add a small `⋮` button to the header. It opens a
  popover (`web/templates/popovers/message_view_header_menu_popover.hbs`, wired through
  `popover_menus.ts`) with **Copy feed link**. For channel and topic views it also has **Add a
  feed** and **Channel feeds**. **Copy feed link** is also added to the left-sidebar channel and
  topic popovers (`left_sidebar_stream_actions_popover.hbs`,
  `left_sidebar_topic_actions_popover.hbs`) and to the "starred" view popover, matching where
  "Copy link" already lives. Links are built server-side: `POST /feed_links` returns the URL.
  That keeps the signing secret off the client.
- **Add or edit feed**: a `dialog_widget` modal (`web/src/channel_feed_modal.ts`,
  `web/templates/channel_feed_modal.hbs`) with a Preview step.
- **Channel settings → Feeds**: a new tab in `stream_settings.hbs`, rendered by
  `web/src/stream_settings_feeds.ts` with `ListWidget`.
- **Organization settings → Channel feeds**: a new admin section
  (`web/templates/settings/channel_feeds_admin.hbs`, `web/src/settings_channel_feeds.ts`) with
  **Add feed**, **Export OPML** and **Import OPML** (GA).
- **Personal settings → Feeds**: a small section in `account_settings.hbs` with **Reset my feed
  links**.
- The *Who can add feeds* and *Feed links* settings go in
  `organization_permissions_admin.hbs`.
- Mobile: out of scope (spec assumption).

This adds a new header control, which is a UX decision. It's recorded here and must be raised in
the PR description for maintainers' review, per `AGENTS.md` ("Don't make design or UX decisions
silently").

---

## R16. Preview rate limit (FR-017) and OPML limits (FR-041)

**Decision**: There's a new rate-limit domain, `channel_feed_preview_by_user: [(60, 10), (3600, 60)]`,
in `DEFAULT_RATE_LIMITING_RULES` (`zproject/default_settings.py`), applied with
`rate_limit_user(request, user, domain="channel_feed_preview_by_user")`. Saving a feed counts
against the same limit, because it fetches too. The OPML import limits are a 1 MB file, at most
500 outlines, parsing with `defusedxml.ElementTree` (DTDs and entities forbidden), and an
all-or-nothing creation inside one transaction. Imported feeds start with `next_fetch_at`
staggered across their interval, to avoid a thundering herd.

---

## R17. Export, import, deletion and the realm lifecycle

**Decision**:
- `ChannelFeed` and `ChannelFeedSeenItem` are added to `zerver/lib/export.py` and
  `zerver/lib/import_realm.py`. Encrypted credential fields are **excluded** from export. Imported
  credentialed feeds become `paused=True, needs_credentials=True`, matching the OPML rules.
  `feed_link_secret` is excluded from export and regenerated, so old links don't work on a new
  server.
- Deleting a channel cascades to its feeds (`on_delete=CASCADE`). Archiving a channel (in
  `do_deactivate_stream`) pauses its feeds with `pause_reason="channel_archived"`. Unarchiving
  doesn't resume them.
- Deactivating the creator has no effect (FR-014). `creator` is `on_delete=SET_NULL`, for realm
  scrubbing.
- Seen-item retention: rows are kept for every item ever seen, so an address change never
  reposts. A feed's seen items are deleted only with the feed.

---

## R18. The "Replace this bot with a channel feed" helper (spec assumption)

**Decision**: For beta, this is documentation only. The RSS integration is a
`PythonAPIIntegration("rss", …)` in `zerver/lib/integrations.py`, and its doc lives in the
python-zulip-api repository. Its listing gets a note that links to the new help article, `starlight_help/src/content/docs/channel-feeds.mdx`, which has a
"Migrating from the RSS bot" section. An automated converter is deferred to GA.
