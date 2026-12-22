# Research: Channel Feeds

**Feature**: `001-channel-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question in the plan's
Technical Context. Each entry records the decision, why, and the
alternatives that were rejected. Nobody was available to answer
questions during planning, so every decision below was made by the
planner from the code; the ones most worth a maintainer's second look
are marked **(review)**.

Code references use symbol names, not line numbers.

---

## R1. Naming: "channel feed" already means something in Zulip

**Finding**: Zulip already uses "Channel feed" for the view of all
topics in a channel (`starlight_help/src/content/docs/channel-feed.mdx`,
`web_channel_default_view` value `channel_feed` in
`web/src/settings_config.ts`, `show_channel_feed_callback` in
`web/src/stream_list.ts`). A `ChannelFeed` model or `channel_feed`
API name would collide with this when developers `git grep`.

**Decision (review)**:

- Code, database and API use **`incoming_feed`** for feeds in
  (`IncomingFeed`, `IncomingFeedItem`, `/incoming_feeds`,
  `incoming_feed` events) and **`feed_link`** for feeds out
  (`feed_link_secret`, `/feed/...`, `zerver/views/feed_links.py`).
- User-facing labels follow the spec ("Channel feeds" panel in
  Organization settings, "Feeds" tab in Channel settings, "Copy feed
  link", "Feed Bot"). The help center articles use distinct slugs
  (`add-a-feed-to-a-channel`, `feed-links`, …) and each links to
  `channel-feed` disambiguation where helpful. The UI label clash is
  flagged in the PR description for the product owner.

**Alternatives considered**: `ChannelFeed` (collides with existing
term); `RSSFeed` (feature also supports Atom/JSON Feed); `Subscription`
(collides with channel subscriptions).

---

## R2. Feed Bot identity: per-realm internal bot

**Finding**: All current system bots (`NOTIFICATION_BOT`,
`WELCOME_BOT`, …) are cross-realm bots in `settings.INTERNAL_BOTS`.
Cross-realm bots bypass `access_stream_for_send_message` and
`check_stream_access_based_on_can_send_message_group` entirely and
cannot be subscribed to another realm's channels. The spec requires
Feed Bot to be **subscribed** to private channels (FR-007) and to fail
visibly when removed from one (Edge Cases). `get_system_bot`'s
docstring records the project's direction: system bots should move
into each realm. `settings.REALM_INTERNAL_BOTS` plus
`setup_realm_internal_bots` / `create_if_missing_realm_internal_bots`
in `zerver/lib/onboarding.py` already implement per-realm, self-owned
internal bots (currently an empty list; Reminder Bot is disabled).

**Decision**: Add Feed Bot to `REALM_INTERNAL_BOTS`
(`var_name: "FEED_BOT"`, `email_template: "feed-bot@%s"`,
`name: "Feed Bot"`), with `FEED_BOT = "feed-bot@zulip.com"` in
`zproject/default_settings.py`. A data migration calls the existing
idempotent setup for existing realms; `do_create_realm` already calls
`setup_realm_internal_bots`. Feed Bot is a `DEFAULT_BOT` owned by
itself (as `setup_realm_internal_bots` does), so it passes the
"bot owner in group" branch of `can_send_message_group` exactly as a
user-created bot would, and normal per-realm send-permission checks
apply to it. Messages are sent with `internal_send_stream_message`
from Feed Bot, looked up with `get_system_bot(settings.FEED_BOT,
realm.id)`.

**Alternatives considered**: cross-realm bot (cannot be subscribed,
bypasses channel permissions — contradicts FR-007 and the Feed Bot
removal edge case); sending as the feed's creator (contradicts FR-016).

---

## R3. Scheduling fetches: supervisor-run management command + queue worker

**Finding**: Periodic per-row work in Zulip is done by long-running
management commands under supervisor that loop with a minute-level
sleep (`deliver_scheduled_messages`, configured in
`puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`,
started in dev by `tools/run-dev`, stopped/restarted by
`scripts/stop-server` / `scripts/restart-server`). Slow outbound HTTP
work is done in queue workers (`outgoing_webhooks`, `embed_links`)
so it can be parallelised and doesn't block the loop.

**Decision**:

- `./manage.py schedule_incoming_feed_fetches` (runs once per server
  under supervisor in `zulip-once.conf`, like
  `deliver_scheduled_messages`): every minute, atomically selects
  feeds with `paused=False` and `next_fetch_time <= now()` using
  `SELECT … FOR UPDATE SKIP LOCKED`, sets `next_fetch_time = now +
  interval` and enqueues `{"incoming_feed_id": id}` on a new
  `incoming_feeds` queue. Advancing `next_fetch_time` before enqueuing
  means a crash never double-fetches; the worker never double-posts
  regardless (R7).
- `zerver/worker/incoming_feeds.py`: `@assign_queue("incoming_feeds")`
  `QueueProcessingWorker` doing fetch → parse → post → update fetch
  state. Multiple worker processes can run in parallel (queue workers
  are sharded by the existing worker config), satisfying 500 feeds per
  realm × many realms (SC-002, SC-005).
- The scheduler does nothing when `settings.INCOMING_FEEDS_ENABLED`
  is `False` (FR-048) and skips realms whose plan lacks the feature.

**Alternatives considered**: cron job (minute granularity but
overlapping runs and no parallelism); Celery-like scheduler (not in
the stack); doing the HTTP fetch inside the scheduler loop (one slow
feed delays all others by up to 10 s).

---

## R4. Outbound fetching and SSRF protection

**Finding**: `zerver/lib/outgoing_http.OutgoingSession` forces
requests through Smokescreen in production (`[http_proxy]` in
`/etc/zulip/zulip.conf`), which denies private/internal ranges unless
the operator configures `allow_ranges`/`allow_addresses`. Link previews
(`PreviewSession`) and outgoing webhooks use it. In development,
no proxy is used.

**Decisions**:

1. **Ordinary feeds and preview** (FR-011): `IncomingFeedSession(
   OutgoingSession)` with `role="incoming_feed"`, timeout 10 s,
   `max_retries=0`, a Zulip User-Agent (`ZulipFeedFetcher/<version>`).
   They inherit exactly the operator's Smokescreen policy, which is the
   spec's "same outbound restrictions as … link previews".
2. **Redirects** are followed manually (`allow_redirects=False`, loop
   up to 5) so the code can: strip `Authorization` and token headers on
   cross-origin hops (FR-027); apply the company-network IP check to
   each hop (FR-030); and decide whether a 301/308 may update the
   stored address (Edge Cases).
3. **Size cap**: `stream=True`, read with `iter_content` accumulating
   at most 2 MB (+1 byte to detect overflow) of *decoded* content
   (requests decodes gzip/deflate/brotli in `iter_content`), then
   abort. A wall-clock deadline of 10 s covers the whole fetch,
   including redirects, not just per-socket timeouts.
4. **Company-network feeds** (FR-029/FR-030): fetched with
   `proxies={}` (bypassing Smokescreen) through a custom
   `requests` adapter that resolves the host itself, rejects the
   request if **any** resolved address is loopback, link-local
   (169.254.0.0/16, fe80::/10 — covers cloud metadata), unspecified,
   multicast, or in `settings.INCOMING_FEEDS_DENIED_NETWORKS`
   (operator-extendable; default also includes this server's own
   addresses and the hosts in `zulip.conf` for PostgreSQL, Redis,
   RabbitMQ, memcached, Smokescreen, camo/go-camo and Tornado), and
   then connects to the validated IP (pinning, to defeat DNS
   rebinding) with SNI and `Host` set to the original hostname.
   This is applied per redirect hop.
5. Feature gate: `settings.INCOMING_FEEDS_COMPANY_NETWORK_ENABLED`
   (default `False`); `zproject/computed_settings.py` forces it to
   `False` when `CORPORATE_ENABLED` (Zulip Cloud) (FR-028).
6. Embedded `user:pass@host` URLs are rejected at validation (FR-001).

**Alternatives considered**: a second Smokescreen role with a
different ACL (Smokescreen doesn't consume roles today, per the
`OutgoingSession` docstring); trusting `getaddrinfo` then letting
urllib3 re-resolve (vulnerable to DNS rebinding).

---

## R5. Parsing RSS / Atom / JSON Feed safely

**Finding**: `defusedxml` and `lxml` are existing dependencies;
`feedparser` is not. `markdownify` is used by
`zerver/lib/markdown/from_html.convert_html_to_markdown` (email
gateway) to turn HTML into Zulip Markdown. `python-dateutil` is
already in `uv.lock` transitively.

**Decision**: An in-house, small parser in
`zerver/lib/incoming_feeds/parse.py`:

- XML (RSS 0.9x/1.0(RDF)/2.0, Atom 1.0) via
  `defusedxml.ElementTree.fromstring` with defaults
  (`forbid_entities=True`, `forbid_external=True`), which rejects
  entity-expansion and external-entity documents without evaluating
  them; DOCTYPEs without entities (old RSS 0.91) still parse.
- JSON Feed 1.0/1.1 via `orjson.loads` with a schema check
  (`version` prefix `https://jsonfeed.org/version/1`).
- Format detection by root element / JSON `version`, not by
  Content-Type (servers lie).
- Output: `ParsedFeed(title, items: list[ParsedFeedItem(key, title,
  link, author, published, summary_html)])`.
- Item key per FR-002: `guid`/`id` → `link` → `sha256(title + "\0" +
  date)`; stored hashed (R7).
- Dates: `email.utils.parsedate_to_datetime` for RFC 822, and
  `dateutil.parser.isoparse` for RFC 3339 (`python-dateutil` declared
  as a direct dependency; no lockfile package change).
- Summary HTML is converted with `convert_html_to_markdown`; Zulip's
  Markdown processor already escapes raw HTML, so no active HTML can
  survive (FR-013). Summaries are truncated at 1,000 characters on a
  word boundary *after* conversion; titles at 200.

**Alternatives considered**: `feedparser` — mature, but a new
dependency with a loose SGML fallback and its own HTML sanitizer whose
output we'd re-process anyway; its parsing cannot be bounded the same
way as `defusedxml`'s.

---

## R6. Making feed-derived content unable to mention anyone

**Finding**: Zulip Markdown supports silent mentions (`@_**Name**`),
which render as mentions without notifying. Mention patterns live in
`zerver/lib/markdown/__init__.py` (`UserMentionPattern`,
`UserGroupMentionPattern`, stream wildcard handling).
`wrap_in_code_block` and `get_unused_fence` in
`zerver/lib/markdown/fenced_code.py` produce inert code blocks.

**Decision**:

- Add a keyword-only `silence_mentions: bool = False` rendering option
  threaded from `internal_prep_stream_message` → `check_message` →
  `render_message_markdown` → Markdown engine, which makes every user,
  user-group and wildcard mention render as silent. The message then
  records no mentions and sends no mention notifications. Feed Bot
  item messages and summary messages always pass
  `silence_mentions=True`. This is enforced in the renderer rather
  than by escaping input text, because Zulip Markdown has no escape
  syntax and regex escaping is easy to get wrong.
- Health notices and the preview's raw-response view put the
  response excerpt inside `wrap_in_code_block` (fence chosen with
  `get_unused_fence`), so it is shown as inert plain text with no
  formatting, links, previews or mentions (FR-015).
- Item messages are sent without link previews (`no_previews`) to
  avoid every feed fetch causing N more outbound fetches.

**Alternatives considered**: inserting zero-width characters after
`@` (corrupts copy/paste and search); quoting all content as code
(unreadable items).

---

## R7. Never posting an item twice

**Decision**: `IncomingFeedItem(feed, item_key_hash, message, date_seen)`
with `UniqueConstraint(feed, item_key_hash)`. The worker, inside one
transaction per item, inserts the row with `ON CONFLICT DO NOTHING`
(`bulk_create(ignore_conflicts=True)` semantics on a single row) and
only sends the message if the insert happened; the message ID is then
stored. Rows are keyed by feed, not by address or channel, so address
changes, channel moves, pause/resume and redirects never repost
(FR-020, SC-003). First fetch after create/import: newest 3 posted,
remainder inserted with `message=None` (FR-008). More than 10 new
items: first 10 posted, the rest inserted and summarised by one
"and N more" message (FR-014). Hashing the key (SHA-256) bounds row
size for pathological 10 KB GUIDs.

A per-feed advisory lock (`SELECT … FOR UPDATE` on the
`IncomingFeed` row for the duration of the fetch-state update) stops
two workers (e.g., a scheduled fetch racing an edit-triggered fetch)
from processing the same feed concurrently.

---

## R8. Encrypting feed credentials

**Finding**: `cryptography` is a dependency (`AESGCM` is already used
in `zerver/views/auth.py`). Server secrets come from
`/etc/zulip/zulip-secrets.conf` via `zproject.config.get_secret`.

**Decision**: `INCOMING_FEEDS_CREDENTIALS_KEY =
get_secret("incoming_feeds_credentials_key")` (32 random bytes,
base64). `scripts/setup/generate_secrets.py` generates it for new
installs and on upgrade (it already adds missing secrets);
`tools/setup/generate-test-credentials`/dev secrets get one too.
Encryption: AES-256-GCM with a random 96-bit nonce and the feed ID
plus the stored origin as associated data, so a ciphertext copied to
another feed or kept across an origin change fails to decrypt (defence
in depth for FR-021). Stored as `BinaryField` `nonce||ciphertext`.
Decrypted only inside the worker/preview immediately before the
request. Without the key, adding/editing a feed with authentication
raises a clear `JsonableError`; feeds without authentication work
(Edge Cases). Secrets are excluded from `zerver/lib/export.py` and
from all `IncomingFeed` serialisers (FR-024).

**Alternatives considered**: Fernet (fine, but AESGCM with AD binding
is already used in-tree and gives origin binding for free);
storing plaintext (violates FR-025).

---

## R9. Hiding token-bearing query strings

**Decision**: The stored address keeps the full URL (needed to
fetch). A single function `redact_feed_url(url) -> str` replaces every
query value with `•••` (keeping names and order) and drops any
fragment. It is the **only** way an address leaves the server: API
responses, events, audit-log `extra_data`, OPML export, health notices,
logging (`logging` calls use the redacted form). The realm data export
(`zerver/lib/export.py`) also stores only the redacted form; after an
import, feeds whose address had hidden values are created paused with
`paused_reason=NEEDS_SECRET` and need the address re-entered,
consistent with the spec's OPML decision.
Editing replaces the address as a whole (FR-026). The serialisers also
return `url_has_hidden_values: bool` so the edit form can explain why
the address must be re-entered to change it.

---

## R10. Who can add / maintain feeds

**Finding**: Realm group-permission settings are declared in
`Realm.REALM_PERMISSION_GROUP_SETTINGS` (`GroupPermissionSetting`)
with a FK on `Realm`, and are automatically wired to
`/realm` PATCH, `realm_update_dict` events, `page_params` and the
Organization permissions UI via `settings_config.ts`. Channel access
is `access_stream_for_send_message`, `access_stream_common`,
`check_basic_stream_access` in `zerver/lib/streams.py`.

**Decision**:

- New realm setting `can_add_incoming_feeds_group`
  (`allow_nobody_group=True`, `allow_everyone_group=False`,
  `default_group_name=SystemGroups.MEMBERS`) (FR-004).
- `zerver/lib/incoming_feeds/permissions.py` holds all checks so they
  are written once:
  - `check_can_add_incoming_feed_to_channel(user, stream)`:
    in `can_add_incoming_feeds_group` **and** has content access
    (`access_stream_common(require_content_access=True)`) **and**
    passes `access_stream_for_send_message` (FR-005). The channel
    picker uses the same predicate on the client (`stream_data`
    helpers) and the server is authoritative.
  - `can_maintain_incoming_feed(user, feed)`: admin/owner, or active
    creator passing the FR-005 channel checks, or active subscriber
    passing `access_stream_for_send_message` (FR-017).
  - `check_incoming_feed_edit_allowed(user, feed, changed_fields)`
    adds FR-018/FR-029 rules for address/auth/channel/company-network.
  - `can_see_incoming_feed(user, feed)`: admin/owner or can read the
    channel's content (FR-023). Used by GET, events and
    `fetch_initial_state_data`.

---

## R11. Feed links: signing, narrow parsing, message selection

**Finding**: `zerver/lib/url_decoding.parse_narrow_url` already
parses `#narrow/...` fragments into `NarrowTerm`s, mirroring the web
app's `parse_narrow`. `zerver/lib/narrow.fetch_messages` +
`zerver/lib/message.messages_for_ids` are what `GET /messages` uses;
they apply all access rules (subscriptions, guest restrictions,
protected history via `ok_to_include_history`, muting via
`exclude_muting_conditions`). `update_narrow_terms_containing_with_operator`
resolves the `with/<message_id>` operator to the message's *current*
channel and topic, which is how Zulip permalinks follow moves.
Spectator (web-public) queries are built with `is_web_public_query=True`
and checked by `is_spectator_compatible`.

**Decisions**:

- **Per-user secret**: new `UserProfile.feed_link_secret`
  (`CharField(32)`, default `generate_api_key`-style random). Not in
  any serializer, event or export (`zerver/lib/export.py` excludes it,
  like `api_key`). Rotated by `do_reset_feed_link_secret(user,
  acting_user)` (Personal settings button, audit-logged FR-039) and by
  `do_deactivate_user` (FR-037). Organization deactivation needs no
  rotation: the endpoint rejects deactivated realms, and realm
  reactivation is an operator action which also rotates all users'
  secrets in `do_reactivate_realm` to satisfy "must not start working
  again".
- **Signature**: `HMAC-SHA256(key=feed_link_secret, msg=
  b"zulip-feed-link\x00v1\x00" + str(user_id) + b"\x00" +
  narrow_path_utf8)`, base64url without padding, truncated to 128 bits.
  The NUL-separated, versioned encoding is unambiguous (FR-033).
  Checked with `hmac.compare_digest` (FR-034). The format suffix
  (`.atom`/`.json`) is **not** signed, so switching format keeps the
  link valid as the spec requires.
- **Generation**: `POST /json/feed_links` `{narrow_path}` → `{url,
  anonymous_url?}`; the server signs; the secret never reaches clients
  (FR-034). The web app computes `narrow_path` with `hash_util`'s
  existing narrow-URL builder.
- **Topic links**: the client includes the `with/<latest message id>`
  operator for topic views (as `hash_util.by_conversation_and_time_url`
  does), so links follow moves and renames (FR-033, SC-006); channel
  operands use the channel ID slug, so renames are harmless.
- **Serving**: `GET /feed/<path:narrow_path>.atom|.json` in
  `zerver/views/feed_links.py`, registered in `zproject/urls.py`
  outside `/json` and `/api` and **without** session authentication:
  the view ignores `request.user` (FR-035) and uses the user from `u`.
  Flow: rate limit by IP (`rate_limit_request_by_ip(request,
  domain="feed_links_by_ip")`, FR-043) → resolve realm from host →
  load user by ID **in that realm** (active, realm active) → verify
  signature → `parse_narrow_url` → `NarrowParameter`s → reject
  operators the web UI wouldn't let them open (`near`, `id` stripped) →
  `fetch_messages(num_before=50, anchor="newest")` →
  `messages_for_ids` with the user's settings → render. Any failure
  before rendering returns the same 404 body (FR-038). Unparseable or
  meaningless narrows with a valid signature render an empty feed
  (Edge Cases).
- **Anonymous links** (FR-040): no `u`/`sig`; allowed only when
  `realm.allow_web_public_streams_access()` and the narrow is exactly
  a channel (optionally + topic / `with`) whose channel is currently
  `is_web_public`; fetched with `is_web_public_query=True` and
  `maybe_user_profile=None`. The spec's note about
  `is_web_public_narrow` is respected: that helper is **not** used.
- **Rendering**: Atom 1.0 via a Jinja2 template
  (`templates/zerver/feed_links/feed.atom.xml`, autoescaped) and JSON
  Feed 1.1 via `orjson`. Content is the message's rendered HTML
  (`content`, already sanitized by the Markdown processor), with image
  and avatar URLs absolute. Message links use
  `zerver/lib/url_encoding.message_link_url`.

---

## R12. Feed-link caching (FR-041, SC-005)

**Decision**: memcached via `zerver/lib/cache` (`cache_get`/`cache_set`
with a 5-minute TTL), plus a strong `ETag` (SHA-256 of the body) and
`If-None-Match` → 304.

- **Shared entries** only for *channel* and *channel+topic* narrows
  with no other operators, where results do not depend on the user
  once access is established: key
  `feed_link:v1:{realm_id}:{stream_id}:{topic_target}:{format}`.
  Muting depends on the user, so shared entries are only used when
  the user has no muted users and has not muted the topic (checked
  cheaply on each request). History visibility can differ
  (protected history), so shared entries are only used when the user
  can access the channel's full history (`can_access_stream_history`)
  — otherwise the per-user path is used.
- **Access is verified on every request before any cache read**
  (signature, user/realm active, `access_stream_common` for content).
  The cache never decides access.
- **Personal entries** (all other narrows, and users not eligible
  above) are keyed by `realm_id` **and** `user_id` and are never
  shared; they're still cached ≤5 minutes to absorb readers that poll
  every minute.
- **Anonymous entries** use a separate `web_public` key namespace and
  re-check `is_web_public` and spectator access on each request
  (US6-2).
- Edits/deletes appear within 5 minutes by TTL expiry (FR-042); no
  invalidation hooks are needed.

**Alternatives considered**: HTTP-level/nginx caching (can't do
per-request access checks); invalidating on every message send (adds
cost to the hot message-send path, against SC-005).

---

## R13. Rate limits

**Decision**: new `DEFAULT_RATE_LIMITING_RULES` domains in
`zproject/default_settings.py` (operator-overridable through
`RATE_LIMITING_RULES`):

- `incoming_feed_preview_by_user`: `[(60, 10), (3600, 60)]` via
  `rate_limit_user` (Edge Cases: preview abuse).
- `feed_links_by_ip`: `[(60, 60)]` via `rate_limit_request_by_ip`;
  this is per client, and cache hits are cheap (FR-043).

---

## R14. Health notices and auto-pause (FR-015)

**Decision**: fetch state on `IncomingFeed`
(`consecutive_failures`, `failure_run_started_at`,
`failure_notice_message`, `last_fetch_status`, `last_fetch_error`).
On a failure: increment; if it becomes 3, post a notice (Feed Bot,
`silence_mentions`, excerpt in `wrap_in_code_block`) and store its ID;
if `now - failure_run_started_at >= 7 days`, set `paused=True`,
`paused_reason=FAILING` and edit the notice's content as Feed Bot
through the existing message-edit action (`do_update_message` in
`zerver/actions/message_edit.py`, content-only edit, no
move notifications). On success: reset all three. If the notice
message was deleted, the edit is skipped and the pause still happens.
Implementation must confirm the exact internal entry point for a
content-only bot edit; if none fits, add a small
`do_edit_feed_bot_notice` wrapper in `zerver/actions/incoming_feeds.py`
rather than duplicating edit logic.

---

## R15. Plan and server gating

**Decision**:

- `settings.INCOMING_FEEDS_ENABLED` (default `True`) gates the whole
  feeds-in half: `page_params`/`register` report
  `server_incoming_feeds_enabled`; views raise
  `JsonableError` when off; the scheduler skips; data retained
  (FR-048).
- `Realm.incoming_feeds_available()` → `False` for
  `PLAN_TYPE_LIMITED` (Zulip Cloud Free); `True` for Standard,
  Standard Free (sponsored), Plus and self-hosted. Exposed as
  `realm_incoming_feeds_available` in `register`.
  `do_change_realm_plan_type` pauses all of a realm's feeds with
  `paused_reason=PLAN` when downgrading to a plan without it; they stay
  paused after upgrade until edited/resumed (consistent with the
  archived-channel rule).
- Feed links (feeds out) are available on all plans; they reuse
  existing message access only.

---

## R16. Channel lifecycle hooks

**Decision**: in `do_deactivate_stream` (archive) pause the channel's
feeds with `paused_reason=CHANNEL_ARCHIVED`; nothing auto-resumes on
unarchive (Edge Cases). Channel deletion doesn't exist as a separate
user action in current Zulip (channels are archived); the FK uses
`on_delete=CASCADE` so feeds disappear if a `Stream` row is ever
deleted (realm deletion, management commands). Feed Bot unsubscribed
from a private channel → next fetch's `access_stream_for_send_message`
fails → `last_fetch_status=CANNOT_POST`, shown in the panel, counted
as a failure for notices (notice itself can't be posted there; status
is visible in the panel).

---

## R17. OPML (GA)

**Decision**: `GET /incoming_feeds/opml` returns OPML 2.0 built with
`xml.etree.ElementTree` (one `<outline type="rss" text= xmlUrl=
zulip:channel= zulip:topic= zulip:interval= zulip:authType=
zulip:username= zulip:headerName=>` per feed, Zulip attributes in a
`xmlns:zulip` namespace; `xmlUrl` is the redacted address per R9).
`POST /incoming_feeds/opml` (multipart file, `fallback_channel_id`)
parses with `defusedxml` (FR-045), validates each entry exactly like
create (reusing `do_create_incoming_feed`), never sets the company
network mark, creates feeds needing a secret (or with hidden-value
addresses) as paused with `paused_reason=NEEDS_SECRET`, and returns a
per-entry result list. Size limit 1 MB / 500 entries.

---

## R18. Audit log and events

**Decision**:

- `AuditLogEventType` gains `INCOMING_FEED_CREATED`,
  `INCOMING_FEED_UPDATED` (extra_data: changed field *names*; old/new
  values only for non-secret fields with redacted addresses),
  `INCOMING_FEED_DELETED`, `INCOMING_FEED_COMPANY_NETWORK_CHANGED`
  (values 950–953), and `USER_FEED_LINKS_RESET` (136, in the 1xx user
  block); see [data-model.md §6](./data-model.md) (FR-031, FR-039, FR-046). Each new
  `modified_incoming_feed` FK is optional; follow existing
  `modified_stream` pattern.
- Events: `incoming_feed` with `op: add|update|remove`, defined in
  `zerver/lib/event_types.py`, sent with `send_event_on_commit` to the
  users from `incoming_feed_visible_user_ids(feed)` (channel
  content-access users ∪ admins); when a feed moves channel, users who
  lose visibility get `remove`, users who gain it get `add` (FR-047).
  `fetch_initial_state_data` adds `incoming_feeds` under
  `event_types=["incoming_feed"]`; `apply_events` handles them;
  `zerver/tests/test_events.py` covers each op. Subscription changes
  that change visibility are handled client-side by refetching
  (`GET /incoming_feeds`) when the Feeds panel opens, mirroring how
  channel settings panels refresh — documented in the API docs.

---

## R19. Frontend placement

**Finding**: Channel/topic menus are
`web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`
and `left_sidebar_topic_actions_popover.hbs` (driven by
`stream_popover.ts` / `topic_popover.ts`); views (starred, mentions,
etc.) use `left_sidebar_*_popover.hbs`; the message view header is
`web/templates/navbar.hbs` / `message_view_header.ts`. Channel settings
tabs live in `web/templates/stream_settings/`. Admin panels follow
`settings_folders.ts` + `web/templates/settings/admin_*.hbs`; personal
settings sections follow `settings_account.ts`.

**Decision**: "Copy feed link" is added to the existing channel, topic,
and view popovers and to the message view header's menu for DM, group
DM and search narrows (FR-032); "Add a feed" and "Channel feeds" to the
channel popover. New modules: `web/src/incoming_feeds.ts` (state, event
handlers), `incoming_feeds_ui.ts` (add/edit modal with Preview),
`settings_incoming_feeds.ts` (org panel), `stream_settings` Feeds tab,
`feed_links.ts` (copy-link flow), and a Personal settings "Feeds"
section with **Reset my feed links**. Visual verification per
`.claude/skills/visual-test`.

---

## R20. Constitution source

**Finding**: `.specify/memory/constitution.md` is the unfilled
template (only placeholders). The project's real governing rules are
`AGENTS.md` and `.claude/rules/*`.

**Decision**: The plan's Constitution Check uses the principles in
`AGENTS.md` (understand before coding, minimal coherent commits, tests
with every change, API changelog + feature level, help-center docs,
"pause and discuss" items: security, migrations, multi-subsystem) as
the gates. Recorded here so `/speckit-analyze` doesn't flag the empty
constitution as a missing gate source.
