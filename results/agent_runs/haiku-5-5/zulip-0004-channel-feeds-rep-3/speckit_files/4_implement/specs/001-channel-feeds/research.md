# Research: Channel Feeds

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Phase 0 was done by reading the repository directly instead of dispatching research agents, because each question
had a specific place to look. Facts below cite the file where they were verified. Each decision lists what was
rejected.

## Verified facts about the existing codebase

- **Constitution**: `.specify/memory/constitution.md` is the unfilled template. No principles to apply.
- **Dependencies** (`pyproject.toml`): `defusedxml`, `markdownify`, `lxml`, `cryptography`, `pynacl`,
  `requests[security]`, `requests-oauthlib` are already declared. `feedparser` is not. `requires-python >= 3.10`.
- **Outbound HTTP** (`zerver/lib/outgoing_http.py`): `OutgoingSession(role, timeout, headers, max_retries, proxies)`
  routes all traffic through the Smokescreen proxy (`http_proxy` host/port from `zproject/config.py`) unless
  `proxies` is given explicitly. The `role` is sent to Smokescreen and is currently not used for ACLs.
- **Secrets** (`zproject/config.py`): `get_secret(key, default)` and `get_mandatory_secret(key)` read from
  `/etc/zulip/zulip-secrets.conf`, with a dev file for development.
- **Encryption precedent** (`zerver/lib/push_notifications.py`): `nacl.secret.SecretBox` with `Base64Encoder`.
- **System bots** (`zproject/computed_settings.py`, `INTERNAL_BOTS`): entries have `var_name`, `email_template`,
  `name`. `get_system_bot(email, realm_id)` in `zerver/models/users.py` looks them up per realm. Existing bots:
  Notification, Email Gateway, Nagios send and receive, Welcome. The Welcome Bot was added in the same way.
- **Group settings** (`zerver/models/realms.py`): `GroupPermissionSetting(allow_nobody_group, allow_everyone_group,
  default_group_name)`. `SystemGroups.MEMBERS = "role:members"` (`zerver/models/groups.py`).
- **Audit log** (`zerver/models/realm_audit_logs.py`): integer `event_type` enum. Channel folders use 900-905.
- **Channel folders** (`zerver/{models,actions,views}/channel_folders.py`): a recent feature of the same shape
  (new model, actions, typed endpoints, audit events). Used as the layout template.
- **Narrow parsing and access** (`zerver/lib/narrow.py`): `NarrowParameter`, `is_web_public_narrow` (line ~159),
  `fetch_messages` (line ~1434), `access_narrow` (line ~1624).
- **Message fetch views** (`zerver/views/message_fetch.py`): `get_messages_backend` (line ~104) and
  `clean_narrow_for_web_public_api` (line ~87), the existing path for web-public unauthenticated reads.
- **Narrow URL encoding** (`zerver/lib/url_encoding.py`): `stream_narrow_url`, `topic_narrow_url`,
  `direct_message_group_narrow_url`, `encode_hash_component`. Used for the narrow path shape in feed links.
- **Deferred work** (`zerver/worker/deferred_work.py`, `zerver/lib/queue.py`): existing queue used for slow jobs.
- **Periodic loop** (`zerver/management/commands/deliver_scheduled_messages.py`): sleeps until the next minute, does
  work, repeats. Run by supervisor (`puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`).
- **Events** (`docs/subsystems/events-system.md`): event types need a schema in `zerver/lib/events.py`, and
  `verify_action` tests.
- **Web app** (`web/src/`): `stream_settings_ui.ts`, `stream_settings_containers.ts`, `stream_popover.ts`
  (left-sidebar "Copy link to channel" at `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`),
  `message_view_header.ts`, `narrow_title.ts`. The `#feed` hash is the interleaved channel view, which is an existing
  concept, not the external feed feature.
- **Migrations**: latest is `zerver/migrations/0818_usersetting_web_right_click_opens_message_actions_menu.py`, so
  the next is `0819`.
- **Help center**: no existing page contains "rss" under `starlight_help/src/content/docs/`. The RSS integration
  page referenced by FR-048 must be located during implementation (the `zulip_rss` script is external to this
  repository). **T002 result (searched 2026-12-24):** no RSS integration page exists under `starlight_help/src/content/docs/`. A case-insensitive search of the help center content and `starlight_help/astro.config.mjs` finds no text match for "rss". **Open:** FR-048 needs a page to attach to, so decide whether to create one or defer FR-048, before commit 15.

## R-1: Feed parsing for RSS and Atom

- **Decision**: Parse RSS 0.9x/2.0 and Atom 1.0 with `defusedxml.ElementTree` and explicit element handling. Reject
  DOCTYPE and entity declarations (defusedxml default behaviour). Treat unknown namespaces as ignorable.
- **Rationale**: `defusedxml` is already a dependency and blocks XML entity expansion and external entities, which
  matters because feed content is untrusted.
- **Alternatives considered**: `feedparser` (widely used, handles many malformed feeds, but adds a dependency that
  has not been reviewed for this use and gives less direct control over size and time limits). `lxml` (already
  present, but needs extra care to disable entity resolution, and defusedxml makes the safe default explicit).

## R-2: No new feed library

- **Decision**: No `feedparser`. The three formats the spec requires (RSS 0.9x/2.0, Atom 1.0, JSON Feed 1.0/1.1) are
  small enough to parse directly. Tests cover the malformed cases the spec cares about (missing guid, missing link).
- **Rationale**: Keeps the dependency set unchanged, which the project treats as a review cost. Explicit parsing
  makes the identity and summary rules in FR-010 and FR-012 easy to read.
- **Alternatives considered**: `feedparser`, rejected per R-1. If the parser proves too limited on real feeds during
  implementation, revisit with a separate review; this would be a commit of its own.

## R-3: HTML-to-Markdown conversion and sanitisation

- **Decision**: Remove `<script>`, `<style>`, `<iframe>`, `<object>`, `<embed>` and event-handler attributes with an
  allowlist-based pass before conversion; convert the remaining HTML with `markdownify` (already a dependency); then
  truncate the Markdown to 1,000 characters at a word boundary where possible. The resulting text is posted as a
  Zulip message and rendered by Zulip's Markdown pipeline, which does not render raw HTML.
- **Rationale**: FR-017 requires that posted messages cannot carry active script or hidden markup. Two layers help:
  strip active and hidden elements before conversion, and rely on Zulip's Markdown renderer to escape any HTML that
  survives.
- **Alternatives considered**: Posting HTML directly (rejected; Zulip messages are Markdown). Using `nh3`/`bleach`
  (not present; adding one would be a new dependency). Relying only on markdownify (rejected; it passes through some
  elements unchanged and does not strip hidden markup).

## R-4: Bounded fetching

- **Decision**: A single function in `zerver/lib/channel_feeds/fetch.py` performs each request with
  `OutgoingSession(role="channel_feed", timeout=10)`, `allow_redirects=False`, and a loop for up to 5 redirects.
  Permanent redirects (301, 308) update the stored address (FR-009); temporary ones (302, 307) do not. The body is
  streamed and aborted at 2 MB. Conditional requests send `If-None-Match` and `If-Modified-Since` from the stored
  validators, and a 304 response is treated as "no new items" without a failure.
- **Rationale**: `requests` follows redirects by default, which hides the 301/308 distinction the spec needs. Streaming
  is the only way to enforce the 2 MB cap before reading the whole body.
- **Alternatives considered**: Letting `requests` follow redirects (rejected; loses the permanent-redirect signal).
  Using a separate worker process per fetch (rejected; too heavy for the expected feed count).

## R-5: Polling and scheduling

- **Decision**: A new management command `deliver_channel_feeds` loops once a minute, like
  `deliver_scheduled_messages`. Each cycle selects feeds with `next_fetch_at <= now` and `paused = false`, claims
  each with a conditional `UPDATE ... WHERE next_fetch_at = <value read>`, and enqueues one `channel_feed_fetch` job
  per claimed feed on `deferred_work`. The job performs the fetch, posts items, and updates status. `next_fetch_at`
  is advanced on claim, so a crashed worker does not cause a tight retry loop.
- **Rationale**: Reuses the established scheduling and queue pattern. The conditional claim makes two pollers safe
  to run side by side. Advancing on claim gives at-most-once fetching per interval.
- **Alternatives considered**: A single loop that fetches inline (rejected; one slow host would delay every feed).
  Cron-style per-feed timers (rejected; no existing mechanism for per-row timers).

## R-6: Posting semantics (at-most-once)

- **Decision**: For each new item, insert a `ChannelFeedItem` row (unique on `(feed_id, item_key_hash)`) before
  sending the message. The message id is written back after sending. A crash between the insert and the send skips
  that item.
- **Rationale**: SC-003 and FR-012 require that no item is posted twice. A crash that loses one item is visible and
  rare; a crash that duplicates items would violate the spec's core promise.
- **Alternatives considered**: Send first, then record (rejected; a crash after send and before record would repost
  the item on the next fetch). A two-phase outbox (rejected; more machinery than the spec justifies).

## R-7: Credential encryption and key handling

- **Decision**: Use `nacl.secret.SecretBox` with a 32-byte key from `get_secret("channel_feeds_encryption_key")`. If
  the key is absent, saving a feed with authentication fails with a clear error (FR-029). Encrypted values are stored
  in `ChannelFeedCredential`. Decryption happens only in `fetch.py`, immediately before the request, and the value is
  sent only to the feed's own address (FR-030).
- **Rationale**: Matches the existing push-notification encryption, so one primitive is reviewed and maintained.
  A separate model keeps secrets out of ordinary feed serialisation.
- **Alternatives considered**: `cryptography.fernet` (also present; SecretBox is the existing precedent, so it wins on
  consistency). Storing secrets in `UserProfile` or the feed row (rejected; leaks through serialisers).

## R-8: Feed-link signing

- **Decision**: The signature is `HMAC-SHA256(key=UserProfile.feed_link_secret, msg="<user_id>:<narrow path>")`,
  hex-encoded in the `sig` parameter. The narrow path is the decoded path string as the server receives it after
  routing. Verification uses `hmac.compare_digest`. The secret is 32 random bytes, generated per user, and Reset
  replaces it.
- **Rationale**: Meets FR-033 (MAC over user id and narrow path, per-user key, constant-time check). Per-user keys
  make Reset affect one user only (FR-036).
- **Alternatives considered**: Deriving keys from the server `secret_key` (rejected; Reset would not be per user
  without extra state). Signing the full URL query (rejected; the signature must bind only user and path).

## R-9: Feed-link rendering and caching

- **Decision**: Build the response through `fetch_messages` for the narrow with a 50-message limit, newest first.
  Cache the rendered body in Django's cache for 5 minutes with key
  `channel_feed_link:<realm_id>:<format>:<narrow>:<user_id or 0>`. ETag is a hash of the newest message id, its
  last-edit timestamp and the message count. A matching `If-None-Match` returns 304 (FR-041).
- **Rationale**: The key includes the user id so that per-user visibility is never shared. For web-public links,
  `user_id` is 0 and all readers share one entry, which meets SC-009.
- **Alternatives considered**: Caching per user for signed links (accepted, as above); caching the raw query result
  rather than the rendered feed (rejected; rendering is the expensive step SC-009 measures).

## R-10: Archived channels and pause reasons

- **Decision**: Add `pause_reason` with values `user`, `channel_archived`, `failures`. Archiving a channel sets
  `channel_archived` on its feeds. Unarchiving clears only that reason. A user pause or a failure pause is never
  cleared automatically.
- **Rationale**: The spec says archived-channel feeds resume on unarchive (Assumptions), but a user who paused a feed
  must not find it resumed by unarchive.
- **Alternatives considered**: A single boolean `paused` (rejected; cannot tell which pause to clear).

## R-11: Permissions

- **Decision**: New realm setting `can_add_feeds_group` (`GroupPermissionSetting`, `allow_nobody_group=True`,
  `allow_everyone_group=False`, default `SystemGroups.MEMBERS`). The spec defines the default as "members, excluding
  guests". The existing `role:members` system group matches that. Editing, pausing and deleting follow FR-018 and are
  checked in the action layer, not only in the view.
- **Rationale**: Uses the same group-setting machinery as `can_create_public_channel_group` and related settings, so
  the settings UI and API come for free.
- **Alternatives considered**: A boolean realm setting (rejected; the codebase has moved to group settings).

## R-12: Feed Bot account

- **Decision**: Add `FEED_BOT` to `INTERNAL_BOTS` with `email_template="feed-bot@%s"` and name "Feed Bot". Migration
  0819 backfills it for existing realms, as was done for other system bots. The bot is subscribed to a private
  channel when a feed is saved there (spec edge case).
- **Rationale**: Matches how Welcome Bot and Notification Bot are created and looked up with `get_system_bot`.
- **Alternatives considered**: A per-feed bot (rejected; the spec requires one system account, FR-013).

## R-13: Company-network fetching (REVIEW-1)

- **Decision**: Feeds with `company_network=true` are fetched with `OutgoingSession(role="channel_feed_internal",
  timeout=10, proxies={})`, which bypasses Smokescreen, while keeping the same time, size and redirect limits. The
  mark can be set only by owners and administrators in the API (FR-023). Commit 12 is isolated.
- **Rationale**: FR-024 requires fetches "from the Zulip server's own network". The existing proxy path cannot reach
  intranet hosts by design.
- **Alternatives considered**: Adding a Smokescreen ACL entry for the role (possible if Smokescreen is configured in
  this deployment; recorded as a follow-up for the operations team, since it changes deployment config rather than
  code). Making the mark a server-wide setting only (rejected; the spec makes it per feed).
- **Blocking status**: Needs a security review before implementation (see plan.md REVIEW-1).

## R-14: Operator switch and analytics

- **Decision**: `CHANNEL_FEEDS_ENABLED` in `zproject/default_settings.py` (default `False` for self-hosted until
  enabled; hosted plan behaviour is an operator configuration, FR-046). When off, the API returns "not available",
  polling does nothing, and feed links return "not found". Analytics (FR-050) use `CountStat` entries in
  `analytics/lib/counts.py`.
- **Rationale**: Matches the existing pattern for server-wide switches and for counted statistics.
- **Alternatives considered**: A realm-level switch (rejected; the spec asks for a server-level switch).

## Resolved clarifications

All NEEDS CLARIFICATION markers from the template are resolved by R-1 through R-14. Two items remain open
and are listed in plan.md: REVIEW-1 (security) and REVIEW-2/REVIEW-3 (migration and API review). The
help-center RSS page location is an implementation-time lookup, not a design decision.
