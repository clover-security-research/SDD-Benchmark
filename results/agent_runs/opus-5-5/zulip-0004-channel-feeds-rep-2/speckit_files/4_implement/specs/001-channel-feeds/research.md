# Phase 0 Research: Channel Feeds

**Feature**: `001-channel-feeds` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Every unknown from the plan's Technical Context is resolved below. Nobody was available to
answer questions, so each decision was made from the spec, the existing Zulip code, and the
project's conventions (`AGENTS.md`, `docs/`). Decisions that change or interpret spec
wording are marked **(spec interpretation)** so `/speckit-clarify` or design review can find them.

---

## R1. Restricted outbound HTTP for normal feeds (FR-010, FR-011, FR-013, SC-010)

**Decision**: Fetch normal feeds with a new `ChannelFeedSession(OutgoingSession)` in
`zerver/lib/channel_feeds/fetch.py` (role `"channel_feed"`, 10-second timeout,
`max_retries=0`). Turn off automatic redirects (`allow_redirects=False`) and follow them by
hand, up to 5 hops. Read the body with `stream=True` and stop after 2 MB
(`iter_content`, counting bytes). Check each hop's scheme (`http`/`https` only), and send
credentials only when the hop's host matches the stored address's host (case-insensitive,
including port). Every hop goes through the same session, so it uses the Smokescreen proxy.

**Rationale**: `zerver/lib/outgoing_http.py:OutgoingSession` already routes requests through
Smokescreen in production (`get_config("http_proxy", ...)`). The supervisor configs also set
`HTTP_proxy`/`HTTPS_proxy` for all queue workers
(`puppet/zulip/templates/supervisor/zulip.conf.template.erb`). Smokescreen blocks private
ranges unless the operator lists them in `[http_proxy] allow_ranges`, which is the
"explicitly allowed" escape hatch from FR-011. Following redirects by hand is the only way
to (a) count hops, (b) find 301/308 versus 302/307 for FR-010, and (c) remove the
`Authorization` or custom header before a cross-host hop (FR-013). `requests` only removes
`Authorization` on a host change, not custom headers.

**Alternatives considered**:
- Plain `requests.get` with `allow_redirects=True`: we couldn't classify redirects, and
  custom auth headers would leak to other hosts.
- An in-process IP blocklist (resolve DNS, then reject private IPs): this duplicates
  Smokescreen, and DNS rebinding can get around it. Smokescreen is the existing control.

**Development note**: `OutgoingSession` uses no proxy when `settings.DEVELOPMENT` is set. So
SSRF tests must check that the session was built with the proxy configuration, by mocking
`get_config` / asserting on `session.proxies`, rather than expecting real network blocking.

## R2. Company-network feeds bypassing Smokescreen (FR-027–FR-030)

**Decision**: Company-network feeds use `ChannelFeedSession(company_network=True)`. It passes
`proxies={}` **and sets `self.trust_env = False`**. Hop, size, timeout and credential rules
stay the same. A new server setting `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` in
`zproject/default_settings.py` defaults to `not CORPORATE_ENABLED`, so it is on for
self-hosted servers and off on Zulip Cloud (spec Assumptions). When it is off, marked feeds
are not fetched. They get the failure reason "company-network feeds are disabled on this
server", and their fetch state shows that reason without counting toward the 7-day
auto-pause. Neither the API nor the UI accepts the mark.

**Rationale**: Passing `proxies={}` alone isn't enough. `requests` reads the `HTTP_proxy`
environment variable that supervisor sets, so without `trust_env = False` the request would
still go through Smokescreen and fail. That would look like the feature not working, and
could hide a real bypass bug in tests. Gating at both the setting and the role check keeps
SC-010 testable: a unit test asserts that `trust_env` is `False` only when
`feed.on_company_network` is set and the setting is on.

**Alternatives considered**: A per-feed Smokescreen role allowlist. Smokescreen doesn't read
`X-Smokescreen-Role` today (see the `OutgoingSession` docstring), so this would need puppet
and Smokescreen ACL changes. That's out of scope.

## R3. Feed parsing library (FR-002)

**Decision**: Add `feedparser` (6.x) to `pyproject.toml` (and the `uv.lock`). Pass it the
bytes we downloaded (never a URL, so feedparser never makes its own requests). Normalize its
output into a small `ParsedFeed` / `ParsedItem` dataclass in
`zerver/lib/channel_feeds/parse.py`. JSON Feed 1.0/1.1 is parsed by our own small
`orjson`-based function in the same module. feedparser 6 does not handle JSON Feed reliably,
and the format is simple.

**Rationale**: feedparser is the de facto standard for RSS 0.9x/1.0/2.0 and Atom, with many
years of handling broken real-world feeds. Zulip's own `zulip_rss` bot in
`python-zulip-api` already uses it, so we keep that bot's parsing behaviour (which helps
with the 212 tickets). feedparser 6 parses XML with `xml.sax` with external entities turned
off. We still cap input at 2 MB before parsing.

**Alternatives considered**: A hand-written `defusedxml` + `lxml` parser (both are already
dependencies). It would be less robust on malformed feeds, and robustness on those feeds is
the point of the feature.

**Item identity**: `sha256(feed_id-independent identity)` where identity is the first
non-empty of: RSS `guid` / Atom `id` / JSON `id`; `link`; `title + "\n" + content`. Items
where all are empty are skipped (spec edge case). Store the hash as a 64-character hex
string.

**Order**: Treat items as newest-first in document order, which is what RSS, Atom and JSON
Feed do in practice. The spec says to order by document order, not by date, because feed
clocks can be wrong. "Three newest" means the first three in the document.

## R4. Converting item content to safe Zulip Markdown (FR-012)

**Decision**: Build each message in `zerver/lib/channel_feeds/render.py`:

```
**[<escaped title>](<sanitized link>)**
*<escaped author> · <date in ISO-like UTC, omitted if missing>*

<summary converted with zerver.lib.markdown.from_html.convert_html_to_markdown, then escaped, truncated to 1,000 chars>
```

Escaping uses a new helper that neutralizes Zulip mention, silent-mention and wildcard
syntax (`@**`, `@_**`, `@*`, `@_*`), stream links (`#**`), and raw HTML-looking text, before
Markdown rendering. The `link` goes through `zerver.lib.markdown.sanitize_url`, and is left
out if that rejects it. Truncation happens after conversion, at a character boundary, and
appends `…`. Messages are sent with `internal_send_stream_message` as Feed Bot. Zulip's
Markdown processor never renders raw HTML, so FR-012's "no raw HTML" is guaranteed by the
renderer. The escaping only has to stop mentions and wildcards.

**Rationale**: `convert_html_to_markdown` is the existing HTML-to-Markdown path (used by the
email gateway). It drops what can't be expressed in Markdown. Defense in depth: even if
escaping missed something, the message is sent with mention notifications suppressed. The
"and N more" and health-notice messages use the same helper.

**Plain-text failure bodies** (FR-004, FR-015): Response bodies shown in previews are
returned as JSON strings and inserted into the DOM with Handlebars' default escaping. In
failure notices, the body (≤500 chars) goes in a ```` ```text ```` code block. Any backticks
in the body are handled by picking a longer fence. That way it renders as plain text.

## R5. Credential encryption (FR-032, FR-033)

**Decision**: AES-256-GCM via `cryptography.hazmat.primitives.ciphers.aead.AESGCM`, which is
already used in `zerver/views/auth.py`. The key is a new secret `channel_feed_secrets_key`
(base64, 32 bytes) in `zulip-secrets.conf`. `scripts/setup/generate_secrets.py` generates it
for development and production. `upgrade-zulip-stage-3` runs `generate_secrets.py
--production`, which adds missing secrets, so upgraded servers get a key automatically.
Stored value: `nonce(12) || ciphertext`, in `ChannelFeed.encrypted_secret`
(`BinaryField`). The associated data is `b"channel_feed:" + realm_id`, which binds a secret
to its organization. `settings.CHANNEL_FEED_SECRETS_KEY is None` → creating or editing
credentials raises `JsonableError("This server is not configured to store feed credentials.")`
(spec edge case).

**Rationale**: AESGCM is authenticated, already used, and needs no new dependency. A single
server-level key matches the "server-level key" wording.

**Alternatives considered**: `cryptography.fernet` (fine, but not yet used in the codebase).
Deriving the key from Django `SECRET_KEY`: rotating `SECRET_KEY` would then silently break
every feed.

## R6. Feed Bot identity (FR-007, FR-018) **(spec interpretation)**

**Decision**: Feed Bot is a **per-organization** system bot (email `feed-bot@<realm host>`,
name "Feed Bot", `bot_type=UserProfile.DEFAULT_BOT`, `bot_owner=None`). It is created lazily
by `get_or_create_feed_bot(realm)` the first time a feed is saved in that organization. The
spec's "one per server" describes product intent: a single recognizable sender. It can't be
met by a cross-realm bot, for these reasons:

- Cross-realm bots (`INTERNAL_BOTS`, e.g. Notification Bot) live in the system realm and
  can't be subscribed to another realm's channels (`bulk_add_subscriptions` asserts
  `user.realm_id == realm.id`). FR-007 and the edge case "Feed Bot unsubscribed from a
  private channel → next fetch fails" both need a real subscription.
- A realm user is visible in the user list and channel member list. That supports the
  "who owns this bot?" goal (G2).

Posting permission: `access_stream_for_send_message` and
`check_stream_access_based_on_can_send_message_group` require ownerless bots to be in the
channel's `can_send_message_group`. Feed Bot gets a narrow exemption from the
**`can_send_message_group`** check only, keyed on `sender.id == realm's feed bot id`. This
mirrors the existing cross-realm-bot exemption on the same line. It is justified because
every path that points a feed at a channel already requires a human who can post there
(FR-006, FR-022). Private channels still require Feed Bot to be subscribed, so channel
administrators can remove it.

**Alternatives considered**: A cross-realm `FEED_BOT` in `INTERNAL_BOTS`. This was rejected
because of the subscription problem above. Posting "as" the creator was rejected by FR-018.

## R7. Scheduling and fetch execution (FR-009, SC-002, SC-009)

**Decision**: Two parts, following existing patterns:

1. **Scheduler**: a new supervisor-managed management command
   `zerver/management/commands/schedule_channel_feeds.py`, modelled on
   `deliver_scheduled_messages` and added to
   `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`. Every 30 seconds it
   selects active feeds with `next_fetch_time <= now()`, using
   `select_for_update(skip_locked=True)` in batches of 100. It moves `next_fetch_time`
   forward by one interval (with ±10% jitter to spread load) and calls
   `queue_event_on_commit("channel_feeds", {"feed_id": id})`.
2. **Worker**: a new queue `channel_feeds` (`zerver/worker/channel_feeds.py`,
   `@assign_queue("channel_feeds")`), added to `$base_queues` in
   `puppet/zulip/manifests/app_frontend_base.pp` and to the queue lists used by
   `scripts/lib/check_rabbitmq_queue.py` and the dev `tools/run-dev`. The worker fetches
   (network I/O outside any DB transaction). It then takes `select_for_update` on the feed
   row in a short transaction to record items, post messages and update fetch state.

**Rationale**: Network fetches can take up to 10 seconds, so they must not block the
scheduler or the request path. Queue workers are Zulip's standard place for high-latency
outbound HTTP (outgoing webhooks, embed links). With 300 feeds at 5 minutes, that's about 1
job per second, well within one worker's capacity. Because the worker runs separately from
message sending, SC-009 holds.

**Alternatives considered**: Cron every minute. This adds up to a minute of latency, and the
puppet cron for a long-running job overlaps runs. A Celery-style per-feed timer doesn't
exist in Zulip.

**Immediate first fetch on save**: `do_create_channel_feed` sets
`next_fetch_time = now()` and `first_fetch_pending = True`, and enqueues immediately on
commit. The user sees the three items within seconds and does not wait for the scheduler.

## R8. First-fetch rule, overflow, address change (FR-008, FR-014, FR-023)

**Decision**: A `first_fetch_pending` boolean on `ChannelFeed`. When it is true, the worker
records *all* item identities, posts only the three newest (oldest of the three first), and
clears the flag. It is set on create, on any address change, on OPML import, and on channel
unarchive (spec edge case: "without posting the items published meanwhile beyond the FR-008
limit"). Otherwise, new items (identities not yet in `ChannelFeedItem`) are posted oldest
first. If there are more than 10, the 10 newest are posted and then one "and N more" message
follows. That message links to the feed's `<link>` site URL if the feed provides one.
Otherwise it only states the count. It never links to the feed address, because the address
may contain a token (FR-035). Every new identity is recorded, including overflow
items, so they are never posted later.

**Rationale**: History is kept per feed and survives edits (FR-023). The flag gives the
"new address can't flood the topic" guarantee without a second table.

## R9. Failure tracking and health notices (FR-015, FR-016, SC-012)

**Decision**: Fields `consecutive_failures`, `first_failure_time`, `last_fetch_status`
(short machine string plus human text), and `failure_notice_message` (FK to `Message`,
`SET_NULL`). When the 3rd consecutive failure happens, Feed Bot posts the notice and its id
is stored. Later failures don't post. When a failure happens and
`now - first_failure_time >= 7 days`, the feed gets `paused_reason = FAILURES` and the
notice is edited via `do_update_message` as Feed Bot (falling back to a new message if the
notice was deleted). A success (including 304) resets the counters and clears
`failure_notice_message`, so a later run can post a new notice. For company-network feeds,
the notice contains the status or error only (FR-015).

## R10. Item record retention and DB growth

**Decision**: `ChannelFeedItem` rows live as long as the feed (spec Assumptions) and cascade
on feed delete. Each row is ~100 bytes. A feed with 50 items per day produces about 18k rows
per year, which is acceptable. The index is `(feed_id, identity_hash)` unique, which is the
only lookup.

## R11. Feed-link URL, narrow parsing and access (FR-036–FR-041, SC-006, SC-007)

**Decision**:
- **Route**: `zproject/urls.py` adds non-API routes
  `re_path(r"^feed/(?P<narrow_path>.+)\.(?P<feed_format>atom|json)$", serve_narrow_feed)`
  in a new `zerver/views/narrow_feeds.py`. The view is a plain Django view (no
  `@zulip_login_required`, no session read), `GET`/`HEAD` only, and gets the realm from the
  subdomain (`get_realm_from_request`).
- **Parsing**: Reuse `zerver/lib/url_decoding.py:parse_narrow_url`, which is already designed
  to match the web app's `parse_narrow`. We pass it `"#narrow/" + narrow_path`. If parsing
  fails, or a term can't be resolved (unknown channel id/user), we return 404.
- **Access**: Convert terms to `NarrowParameter` and call `zerver/lib/narrow.py:fetch_messages`
  with `user_profile=<linked user>`, `anchor=LARGER_THAN_MAX_MESSAGE_ID`, `num_before=50`.
  This is the same function `GET /messages` uses, so every access rule from FR-039 is
  enforced by existing, tested code. If access is lost, `access_narrow` returns `False` and
  `fetch_messages` returns empty rows, which gives a valid empty feed and so meets FR-039.
  Messages are then serialized with `messages_for_ids` (`apply_markdown=True`) for each
  user, as the API does.
- **Unsigned (web-public) links**: Call `fetch_messages(user_profile=None,
  is_web_public_query=True)` only if `is_web_public_narrow(narrow)` and
  `realm.allow_web_public_streams_access()`. Otherwise return 404 (FR-043).
- **Durability (SC-007)**: Channel operands in web URLs are `<id>-<slug>`, and
  `parse_narrow_url` resolves them by id, so renames don't matter. Topic links copied by the
  web app include `/with/<message_id>` when available. The `with` operator follows topic
  moves (`update_narrow_terms_containing_with_operator`). Without `with`, a renamed topic
  gives a valid but empty feed. That's "no error status", which is what FR-040 requires.
  User changes don't affect the signature (R12).

## R12. Feed-link signatures and reset (FR-037, FR-038, FR-042)

**Decision**: A new model `UserFeedLinkKey(user_profile OneToOne, secret, date_created)`.
The row is created lazily the first time the user requests a link. Signature:
`base64url(HMAC-SHA256(key=secret, msg=f"{user_id}:{narrow_path}"))` without padding (43
chars), compared with `hmac.compare_digest`. Reset replaces `secret` and writes the
`USER_FEED_LINKS_RESET` audit log. Links are signed **by the server** through
`POST /json/users/me/feed_links`, so the secret never reaches the client. A missing key row,
a deactivated user, a deactivated realm, a mismatched realm, or a bad signature all lead to
the same `HttpResponseNotFound` with the same body (FR-038).

**Rationale**: A separate table avoids a migration on `zerver_userprofile` (very large on
Zulip Cloud). `narrow_path` is canonicalized before signing and before verifying
(percent-decoding normalized via `parse_narrow_url` → re-encode), so harmless
re-encoding by feed readers doesn't break links.

**Alternatives considered**: Signing in the browser with WebCrypto. That would put the
signing secret in `/register` state.

## R13. Feed-link caching (FR-044, SC-008) **(spec interpretation)**

**Decision**: Django cache (memcached), TTL 300s, key
`narrow_feed:{realm_id}:{audience}:{format}:{sha256(canonical narrow_path)}`, where
`audience` is:

- `public` for unsigned web-public links.
- `channel` when the narrow has only `channel` plus optional `topic`/`with` terms, the
  channel is public (not `invite_only`) with `history_public_to_subscribers`, and the linked
  user is a non-guest member. Every such user gets identical results from `fetch_messages`
  (full history, no muting applied in a channel narrow). The access check still runs on
  **every** request before the shared cached body is served.
- `user:{user_id}:{key_version}` for everything else (personal narrows, private channels,
  guests, search, DMs).

The ETag is a quoted `sha256` of the body. `If-None-Match` → 304. Responses set
`Cache-Control: private, max-age=300` for signed links (`public` for unsigned ones).

**Rationale**: This meets SC-008 for the common case (a public channel followed by many
members renders once per 5 minutes) without ever sharing content across access levels.
Personal views can't be shared.

## R14. Feed output formats (FR-037, FR-041)

**Decision**: Atom via Django's built-in `django.utils.feedgenerator.Atom1Feed`. JSON Feed
1.1 is hand-built with `orjson` (it's a simple schema). Each entry has: id
`tag:<realm host>,<year>:message/<id>`, title (`<sender> in #channel > topic` or
`<sender> (direct message)`), content = rendered message HTML (already sanitized by Zulip's
Markdown processor, with relative URLs made absolute), author name, avatar (absolute
`avatar_url`), published/updated (`last_edit_time`), and link (`message_link_url`). Avatar
and image URLs go through the existing Camo/absolute-URL helpers.

## R15. Group permission setting (FR-048)

**Decision**: `Realm.can_add_feeds_group` (FK `UserGroup`), declared in
`Realm.REALM_PERMISSION_GROUP_SETTINGS` with
`GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False,
default_group_name=SystemGroups.MEMBERS)`. It's exactly the `can_create_bots_group` pattern,
so it gets the standard picker, events, audit logs and API docs. The migration follows the
existing three-step pattern for group settings (add nullable FK → backfill members group per
realm → set non-null).

## R16. Plan gating and server feature flag (FR-049, spec Assumptions)

**Decision**: `settings.CHANNEL_FEEDS_ENABLED` (default `True`). Plus
`realm.plan_type != Realm.PLAN_TYPE_LIMITED or not settings.CORPORATE_ENABLED` for "hidden on
Zulip Cloud Free". The check is centralized in `zerver/lib/channel_feeds/access.py:
channel_feeds_available(realm)`. `/register` exposes `server_channel_feeds_enabled` (the
combined realm/server value), `server_channel_feeds_company_network_enabled`, and
`server_channel_feed_credentials_supported`. When the feature is unavailable, endpoints raise
`JsonableError("Channel feeds are disabled on this server.")` (or "…for this organization's
plan"), the scheduler skips the feeds, and feed links return 404.

## R17. Who can maintain a feed (FR-020, FR-022, FR-029, FR-035)

**Decision**: A single function, `access_channel_feed_for_update(user, feed_id,
changed_fields)` in `zerver/lib/channel_feeds/access.py`, is the only authorization path for
PATCH and DELETE:

- The user must be able to access the channel's metadata. Otherwise return "Invalid feed ID",
  so we don't reveal the feed exists.
- Maintainer if: `user.is_realm_admin` **or** `feed.creator_id == user.id` **or** (not
  `user.is_guest` and subscribed to `feed.channel`).
- `on_company_network` and the `url`/`auth_*` fields of a company-network feed: admin only.
- Moving a channel requires `can_post_in(destination)` and maintainer status in the
  destination (an admin, or subscribed non-guest; being the creator doesn't count for a
  channel the feed isn't in yet).

The serializer `channel_feed_dict(feed, for_user)` uses the same `is_feed_maintainer`
predicate to choose a full `url` versus `url_host`. Tests cover each branch.

**Note on creators who lost access**: FR-020 lists "its creator" as a maintainer. A creator
who was removed from a private channel can no longer access its metadata, and the first
check wins (they can't edit). Being the creator doesn't grant access to a channel.

## R18. Real-time events (FR-026, FR-051)

**Decision**: A new event type `channel_feed` with ops `add`, `update`, `remove`. Recipients
are `can_access_stream_metadata_user_ids(feed.channel)`. We send **two** `send_event_on_commit`
calls: maintainers get the full `url`, the rest get only `url_host` (FR-035). Feeds are
**not** in the `/register` initial state. The Feeds panel and org settings section fetch
`GET /channel_feeds` when opened, and apply events while open. This keeps `/register`
payloads unchanged and avoids stale redaction when maintainer status changes.

## R19. Rate limiting preview (FR-005)

**Decision**: A new rule in `DEFAULT_RATE_LIMITING_RULES`, `"channel_feed_preview_by_user":
[(60, 10), (3600, 60)]`, enforced with a `RateLimitedObject` subclass
`RateLimitedChannelFeedPreview` in `zerver/lib/rate_limiter.py`. This follows the
`RateLimitedSpectatorAttachmentAccessByFile` pattern.

## R20. OPML export/import (FR-045–FR-047; GA phase)

**Decision**: `zerver/lib/channel_feeds/opml.py`. Export uses `xml.etree.ElementTree` to
write OPML 2.0. `<outline type="rss" text=name xmlUrl=url>` with Zulip attributes in a
namespace (`xmlns:zulip="https://zulip.com/ns/channel-feeds"`): `zulip:channel`,
`zulip:topic`, `zulip:interval`, `zulip:auth`, `zulip:username`, `zulip:headerName`. Import
parses with `defusedxml.ElementTree` (already a dependency). The import is capped at 1 MB and
500 outlines, and each outline is created through the same `do_create_channel_feed`
validation, with `first_fetch_pending=True`. Feeds needing a secret get
`paused_reason=NEEDS_CREDENTIALS`. Every `<outline>` (nested ones included) that has an
`xmlUrl` creates one feed. Others are reported as skipped.

## R21. Realm export/import (spec Assumptions: org data export)

**Decision**: Add `zerver_channelfeed` and `zerver_channelfeeditem` to
`zerver/lib/export.py`, leaving out `encrypted_secret` and fetch validators. In
`zerver/lib/import_realm.py`, remap ids, set `paused_reason=NEEDS_CREDENTIALS` where
`auth_type != NONE`, set `on_company_network=False`, and set `next_fetch_time=now`. Follow
the `ChannelFolder` creator-remapping pattern. `UserFeedLinkKey` is **not** exported, so links
from the old server stop working on the new one. That's the safe default.

## R22. API versioning

**Decision**: The repository's `ZULIP_VERSION` is `14.0-dev`, so OpenAPI notes say
"New in Zulip 14.0 (feature level ZF-xxxxxx)" via `tools/create-api-changelog`. **(spec
interpretation)**: the PRD's "Zulip Server 12.0-beta1" timeline was written against an older
release train. The version label comes from the repository state.

## R23. "View menu" placement for Copy feed link (FR-036) **(spec interpretation)**

**Decision**: Zulip has no single "view menu" shared by every narrow. Copy feed link will be:
- a new item in the channel and topic popovers
  (`left_sidebar_stream_actions_popover.hbs`, `left_sidebar_topic_actions_popover.hbs`), next
  to the existing "Copy link to channel/topic";
- a new item in the left-sidebar views popovers for @-mentions and Starred messages
  (`left_sidebar_navigation_area_popovers.ts`);
- a new item in the direct message conversation popover; and
- for every narrow, including search, a "Copy feed link" item in the message view header
  (`message_view_header.ts`), which is the one place present in all narrows.

Final placement is for design review. The backend and URL contract don't depend on it.

## R24. Help center and naming

**Decision**: New help center articles
`starlight_help/src/content/docs/add-a-feed-to-a-channel.mdx`,
`manage-channel-feeds.mdx` and `follow-zulip-in-a-feed-reader.mdx`, plus updates to the RSS
integration doc ("Replace this bot with a feed") and the organization permissions article.
As the spec requires, UI strings avoid the bare phrase "channel feed", because
`channel-feed.mdx` already means the all-topics view. Internally, code uses `channel_feed`
(models, endpoints) for greppability. This isn't user-facing.
