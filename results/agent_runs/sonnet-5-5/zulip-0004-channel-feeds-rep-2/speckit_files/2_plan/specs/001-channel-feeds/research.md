# Research: Channel Feeds

All decisions below resolve open technical choices; none required user input.

## R1. Feed Bot
- **Decision**: Add a realm-internal system bot `FEED_BOT` (`feed-bot@%s`, "Feed Bot") to `REALM_INTERNAL_BOTS`-style config, created lazily per realm via a `get_or_create_feed_bot(realm)` helper at first feed save, not by data migration.
- **Rationale**: avoids a data migration across all realms; reuses `get_system_bot`; sender never a person (US2). Private-channel posting (FR-005) is done by subscribing the bot to the channel on save/move (bot posts bypass posting restrictions per spec Assumptions).
- **Alternatives**: a bot per feed (breaks "organization-owned", multiplies users); Notification Bot (wrong identity, not per-realm).

## R2. Feed parsing
- **Decision**: parse RSS/Atom with `lxml`+`defusedxml` (XXE/entity-expansion safe) and JSON Feed with `json`; normalise to a `FeedItem` dataclass (id, link, title, author, date, summary_html). Summary HTML → Markdown through existing `zerver/lib/markdown/from_html.py` (markdownify), truncated to 1,000 chars.
- **Rationale**: no new dependency, no provisioning change; parsers are small for the three formats required.
- **Alternatives**: `feedparser` (new dependency, lenient but large, needs uv lock/provision); hand-rolled regex (unsafe).

## R3. Fetch routes and SSRF (security-sensitive)
- **Decision**: one `fetch_feed(feed, ...)` used by both preview and scheduled fetch (FR-003, FR-021). Normal feeds use `OutgoingSession` (Smokescreen). Company-network feeds use a direct `requests` session with a custom adapter that validates every hop (initial URL and each redirect, redirects handled manually, max 5) and checks the *connected peer IP* (defeats DNS rebinding) against a blocklist in `network_guard.py`: loopback, link-local (incl. 169.254.169.254, fd00:ec2::254), unspecified, multicast, and the server's own listening addresses. Route read from the feed's current mark at fetch time. Timeout 10 s, stream-read capped at 2 MB, `http`/`https` only.
- **Rationale**: matches FR-021/024 without enabling arbitrary internal access beyond what the "company network" mark intends; admin-only mark and FR-023 limit who can aim it.
- **Alternatives**: configuring Smokescreen ACL roles (Smokescreen does not consume roles today and would need per-deployment config); blocklist by hostname only (rebinding-vulnerable).
- **Dev/test**: in `DEVELOPMENT`/tests the Smokescreen proxy is disabled by `OutgoingSession`; tests mock `requests` via `responses` (already used).

## R4. Credentials
- **Decision**: `credentials` stored as one Fernet-encrypted JSON blob (`{type, username,password}` or `{header_name, header_value}`) in a `BinaryField`; key from new secret `channel_feeds_encryption_key` (`get_secret`). Serializers expose only `has_credentials` and `authentication_type`. Decrypt only inside `fetch_feed`. Saving auth without key → 400 (FR-028). Audit `extra_data` stores changed field names only. Logging filters/redaction: request objects never logged with headers.
- **Rationale**: `cryptography` already a dependency; single blob prevents partial leakage and keeps username/header name write-only (spec Assumptions).
- **Alternatives**: encrypt per field (more columns, no benefit); store hashed (unusable).

## R5. Scheduling
- **Decision**: management command `poll_channel_feeds` (supervisor program in `zulip-once.conf`, plus `tools/run-dev`, `scripts/restart-server`/`stop-server`) wakes every 30 s, selects due feeds (`next_fetch_time <= now`, not paused, realm feature enabled) with `select_for_update(skip_locked=True)` in bounded batches, advances `next_fetch_time` (with jitter) and enqueues ids on queue `channel_feed_fetch`. The `ChannelFeedFetchWorker` fetches one feed per event; one slow feed cannot block others (FR-041).
- **Rationale**: mirrors `deliver_scheduled_messages` + `QueueProcessingWorker` patterns; documented in `docs/subsystems/queuing.md`.
- **Alternatives**: cron every minute (not used elsewhere in repo for per-row jobs); in-process threads (against architecture).

## R6. Item identity, concurrency, redirects
- **Decision**: `ChannelFeedItem(feed, item_key)` unique; item_key = guid/id else link, stored hashed (SHA-256) to bound length. Posting happens in a transaction that locks the feed row; new items are inserted with `bulk_create(ignore_conflicts=True)` first so concurrent fetches cannot double-post. First fetch after save posts 3 newest and records the rest. Identity follows the feed row, so address/channel edits don't clear items (FR-016). 301/308 update `url`; others followed only. Conditional requests via stored `etag`/`last_modified`.

## R7. Failure notices and pausing
- **Decision**: `consecutive_failures`, `first_failure_time`, `notice_message_id`. On 3rd failure post one notice and store its message id; at 7 days of continuous failure set `paused=True` and edit the notice via `do_update_message`. Excerpt omitted when `authentication_type != none` or `company_network` (FR-029), for notices always; for previews omitted unless viewer is admin. Archived destination → `needs_attention` status, no failure counting.

## R8. Untrusted content
- **Decision**: rendered messages are built from escaped components: title/author inserted as plain text with Markdown metacharacters escaped (including `@`, `#`, `` ` ``, `[`, `]`, `*`, `_`); summaries go through markdownify then a pass that neutralises mentions (`@**`, `@_**`, `@*…*`, `@all/everyone/channel/topic`) with a zero-width-joiner-free escape (backslash form) and drops non-`http(s)` link schemes. Verified by unit tests with hostile fixtures.
- **Alternative**: posting with a flag that disables mention parsing – no such Markdown option exists; escaping is the repo-consistent approach.

## R9. Permissions
- **Decision**: new realm group setting `can_add_feeds_group` registered in `Realm.REALM_PERMISSION_GROUP_SETTINGS` with `GroupPermissionSetting` (default Members system group, `allow_everyone_group=False`, `allow_nobody_group=False`, guests excluded via default). Maintain check: creator, realm admin, or subscribed to `feed.channel` (single helper `can_modify_channel_feed`), reused by actions and listing. Listing limited with existing `access_stream_by_id`/accessible-channel helpers.

## R10. Frontend decisions (flagged for design review)
- "Copy feed link" is added to the existing narrow/view actions menu (message view header popover / channel & topic menus) using the clipboard helper already used for "Copy link to channel/topic"; for web-public channels the menu shows the unsigned link variant as a second item (not a silent replacement).
- Feeds panel is a new tab in channel settings with add/edit modal (preview inline), mirroring `stream_settings` and the playgrounds/linkifier admin-table pattern. Building icon via existing icon font/Font Awesome set. "Reset my feed links" goes in personal settings under a new "Feeds" section with a confirm modal.
- Help articles added/updated under `starlight_help`.

## R11. Feed links
- **Decision**: URL `/feed/<narrow path>.atom` (or `.json`) with `u` and `sig`. Server parses the path with a new Python narrow-path parser (mirrors `web/src/hash_util.ts` operators; unsupported → 404), producing a *canonical view string* where `channel/42-ward-7` canonicalises to `channel:42` (slug dropped, FR-033), operators sorted, search text kept. `sig = HMAC-SHA256(user.feed_link_secret, "feedlink-v1:" + user_id + ":" + canonical)`, base64url, compared with `hmac.compare_digest`. Unsigned links only for canonical views limited to `channel:<id>[/topic]` where the channel is web-public (FR-037).
- **Secret**: `UserProfile.feed_link_secret` (random 32 bytes hex, default generated); reset regenerates it. Inactive users / bad sig / unknown user / bad path all return one identical 404 (FR-038) via a single code path with constant-time compare executed even when the user is unknown.
- **Access & content**: messages fetched with the existing narrow machinery (`zerver/lib/narrow.py`, `get_messages_backend` internals) as the requesting user, limit 50, so access, history-restrictions and archived/unsubscribed rules are inherited; no access → empty feed (FR-035).
- **Cache**: key = hash(canonical view, audience), where audience is `public` for web-public/unsigned, `realm` for non-personalised views that every entitled user sees identically (public channels where `history_public_to_subscribers`/world-readable), else `user:<id>`. Cache TTL 300 s; the *access gate* (can this user open this view now?) runs every request before cache lookup so a user who loses access gets an empty feed rather than cached content (SC-009). Personalised views (mentions, starred, DMs, search, history-restricted) always use `user:<id>`. `ETag` = hash of content, `Last-Modified` from newest item; `If-None-Match`/`If-Modified-Since` → 304.
- **Alternatives**: store feed tokens in a table (extra lookups, spec says links are not stored); per-link random token (not bound to view).

## R13. OPML (GA)
- Use `defusedxml` to parse and `lxml` to write OPML 2.0; admin-only endpoints `GET /json/channel_feeds/export`, `POST /json/channel_feeds/import`; 1 MB / 500-outline cap; duplicates keyed on (url, channel); imported feeds `company_network=False`, creator = importing admin, auth types → paused with `needs_credentials` status.

## R12. Delivery order (commits/slices)
1. Settings, models, migrations, realm setting, bot helper. 2. Fetch/network guard/parse/render libs (+tests). 3. Actions, REST API, events, audit, OpenAPI + changelog. 4. Scheduler + worker + run-dev/puppet/docs. 5. Feed-link signing/serving/caching (+personal reset). 6. Web UI: Feeds panel, Copy feed link, personal reset. 7. Help center + operator docs. 8. (GA) OPML.
