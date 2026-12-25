# Phase 0 Research: Channel Feeds

No NEEDS CLARIFICATION remained in the Technical Context; the choices below
resolve design questions the spec leaves open. Nobody was available to answer
questions, so each was decided and recorded here.

## D1. Feed Bot identity
- **Decision**: Add `FEED_BOT` (`feed-bot@%s`, "Feed Bot") to `REALM_INTERNAL_BOTS`-style per-realm bots, created lazily on first feed (migration backfills nothing), as a system bot owned by no user. Posts use `internal_send_stream_message`/`do_send_messages`.
- **Rationale**: Matches the existing `REMINDER_BOT`/Notification Bot pattern; satisfies FR-013 (no creator coupling).
- **Alternatives**: bot per feed (many bot users, ownership problem); post as creator (breaks FR-013).
- **Private channels (FR-005)**: on save, subscribe Feed Bot to the channel (`bulk_add_subscriptions`); on channel move, subscribe to the destination. Archived/deleted channel → pause with status.

## D2. Scheduling and fetching
- **Decision**: Management command `poll_channel_feeds` (supervisor program, run once per server like `deliver_scheduled_messages`) selects feeds with `next_fetch_at <= now` (jittered per feed: `next_fetch_at = now + interval + hash(feed.id) % 60s`), enqueues `{feed_id}` on RabbitMQ queue `channel_feeds`. Worker re-loads the feed under `select_for_update(skip_locked=True)` and only fetches if still due, which makes overlapping polls safe (FR-014, edge case).
- **Rationale**: Reuses the queue worker framework, bounded concurrency and retry/failure logging.
- **Alternatives**: cron + direct fetch (no spreading/backpressure); Celery (not in stack).

## D3. HTTP fetching and SSRF
- **Decision**: A `FeedSession(OutgoingSession)` with role `zulip-feeds`, `timeout=10`, streamed body capped at 2 MB, redirects followed manually (≤5) so each hop is re-validated, scheme limited to http/https, 301/308 update `url`. Preview and polling share one `fetch_feed()` function (FR-003).
- **Company-network (FR-023)**: Smokescreen has one global allow/deny list. Add `[feeds] company_network_proxy` zulip.conf option naming an *operator-provisioned* second Smokescreen listener whose ACL permits internal ranges; feeds with `on_company_network=True` use it. If unset, marked feeds fail with a clear "not configured" status (no in-process bypass). Documented in `docs/production/`.
- **Alternatives**: direct connection from the app (removes SSRF protection); per-feed Smokescreen role (Smokescreen does not consume roles today).
- **Address edits (FR-021)**: only administrators may change `url` on a company-network feed; the server rejects otherwise.

## D4. Parsing
- **Decision**: `feedparser.parse(bytes)` for RSS/Atom with entity/DTD expansion rejected before parsing (reject `<!DOCTYPE` with `<!ENTITY`), stdlib `json` for JSON Feed 1.0/1.1. Item key = id/guid, else link; neither → skipped and counted. Stored key = SHA-256 of key (`ChannelFeedItem.item_hash`).
- **Alternatives**: `defusedxml` + custom parser; rejected for scope.

## D5. Message rendering and no-notification rule
- **Decision**: Summary HTML → Markdown via `convert_html_to_markdown`, truncated at 1,000 chars. Zero-width-escape `@`, `#**`, `:` mention syntaxes in all feed-supplied text, and post via a `mention_backend`-less path with `acting_user=None`; add a test that `@**all**` in item text yields no `wildcard_mentioned`/`mentioned` flags (FR-015). Topic template: `{feed}`/`{author}` expansion, fallback to feed title, truncated to `MAX_TOPIC_NAME_LENGTH`.
- **Cap (FR-011)**: ≤10 item messages, then one "and N more" message. First save posts 3 newest and records all others.

## D6. Dedupe across edits/moves
- **Decision**: `ChannelFeedItem` unique on `(feed, item_hash)`; rows are inserted with `bulk_create(ignore_conflicts=True)` *before* posting inside the locked transaction and only the newly inserted ones are posted. History belongs to the feed, so address edits and channel moves keep it.

## D7. Secrets (FR-020)
- **Decision**: Fernet (`cryptography`) with key from `secrets` entry `channel_feed_encryption_key` (new `get_secret`); ciphertext in `auth_secret_encrypted` (BinaryField/text). Never serialized (serializer builds output from an explicit allow-list), never logged: fetch code logs only feed id; excerpts pass through `redact(text, known_secrets)`. Changing host or auth type clears the stored secret unless a new one is supplied in the same request. Missing key → authenticated feeds rejected with `FeedEncryptionNotConfiguredError`.
- **Alternatives**: DB-level pgcrypto (key handling worse); reuse of bot `api_key` pattern (plaintext).

## D8. Permissions
- **Decision**: `Realm.can_add_feeds_group` (GroupPermissionSetting; default `members` system group; `allow_everyone_group=False`; `allow_nobody_group=True`; guests excluded by `allowed_system_groups`). Edit/pause/delete allowed to creator, realm admins, or a current *subscriber* of `feed.channel` (single helper `can_manage_feed(user, feed)`, used by every view). Destination channel changes require `access_stream_by_id` for the editor. Company-network mark and, for such feeds, address changes require `user.is_realm_admin`.
- **Listing**: `GET /channel_feeds?channel_id=` returns only feeds whose channel the caller can access; secrets omitted.

## D9. Feed-link signing (FR-027..035)
- **Decision**: `UserProfile.feed_link_secret` (random 32 bytes, urlsafe, generated lazily/at migration; regenerate on reset). URL: `/feeds/{user_id}/{signature}/{narrow_path}.atom|.json`. Narrow path is the web-app hash form (e.g. `channel/9-general/topic/foo`). The signature is `HMAC-SHA256(secret, canonical_view_key)` where `canonical_view_key` is built from **stable IDs only** (`channel:{id}`, `topic:{channel_id}:{topic-name?}`, …). Topic names are mutable, so a topic view is bound to `(channel_id)` plus a per-link topic filter that is **not** signed but is re-checked: the link signs `channel:{id}` and the topic part only narrows results within content the user may already see, so renames/moves change the result set but never grant access. Compared with `hmac.compare_digest`. Failure modes all return the same 404 body.
  - Personal views (mentions, starred, search, DMs) sign `user:{id}:{view_type}[:{query-hash or dm-user-ids}]`, resolving DM participants by IDs.
- **Access at request time**: build the narrow with `NarrowBuilder` for the signing user (`fetch_messages`, `num_before=50`), so lost access yields an empty valid feed (spec decision), never 4xx.
- **Web-public (FR-033)**: unsigned path `/feeds/public/{narrow_path}.atom`, uses `is_web_public_narrow` + `get_web_public_streams_queryset`; 404 if not currently web-public.
- **Deactivation**: inactive user → 404 identical to bad signature.
- **Alternatives**: per-link random tokens in DB (storage, no stateless verification); signing channel names (breaks on rename).

## D10. Caching (FR-034)
- **Decision**: Django cache key `feed_link:{format}:{audience}:{view_key}:{content_version}` with 5 min TTL, where `audience` = `user:{id}` for personal views and for channel/topic views of *private/limited-history* channels, and `public` / `realm-members` access classes only when the content is provably identical (web-public → `public`; public channel with full history → `member:{realm}:{role-class: guest|non-guest}`). ETag = hash of rendered body; `If-None-Match`/`If-Modified-Since` → 304. Cache stats counters feed FR-043.
- **Alternatives**: one cache per narrow path as in the PRD — rejected as unsafe (spec Assumptions).

## D11. Web UI and events
- **Decision**: New realm-level "Channel feeds" settings panel and channel-settings "Feeds" tab following the user-groups/channel-folders patterns; Add-feed modal via `dialog_widget`; "Copy feed link" added to narrow view menus (`popover_menus`). Server events: `channel_feed` with `op` in `add|update|remove`, sent to users who can access the channel; admins-only fields (company-network detail) filtered per user. New realm property in `realm` events / `state_data`.

## D12. OPML (GA)
- **Decision**: `GET /export/channel_feeds` → OPML 2.0; `POST /import/channel_feeds` multipart with `fallback_channel_id`. Parsed with `defusedxml`-hardened settings (stdlib `xml.etree` with DTD rejection). Imported feeds created paused when auth type ≠ none; `on_company_network=False` always unless an admin passes the flag.

## D13. Metrics and audit (FR-040, FR-043)
- **Decision**: New `AuditLogEventType` values `CHANNEL_FEED_CREATED/UPDATED/DELETED/COMPANY_NETWORK_CHANGED` and `USER_FEED_LINKS_RESET`; `extra_data` for updates lists changed field names only. Aggregate counts via `analytics` `CountStat`s (`feeds_posted::day`, `feed_fetch_failures:cause`, `feed_link_requests::day`, cache hits/misses) — to be detailed in tasks.

## D14. Instance controls
- **Decision**: `settings.ENABLE_CHANNEL_FEEDS` (default True, `zulip-secrets`/`settings.py` override); view decorators return 404/`JsonableError` when off; poll daemon exits idle. No plan gating in code: FR-042 availability follows from not restricting by `plan_type`; revisit in tasks if Cloud billing requires it.
