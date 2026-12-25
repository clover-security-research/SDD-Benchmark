# Research: Channel Feeds

**Feature**: `001-channel-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

This document resolves every open technical choice for the plan in
[plan.md](plan.md). No clarification session was available, so each
decision below was made by the planner and is recorded here as the
decision of record. Items marked **REVIEW** are security-sensitive or
product-sensitive and should be confirmed by a maintainer before
implementation of that part starts.

## Repository facts relied on

| Fact | Where it lives |
|------|----------------|
| Outbound HTTP goes through `OutgoingSession`, which requires a timeout, routes through Smokescreen (SSRF proxy) and tags each request with a role header | `zerver/lib/outgoing_http.py` |
| Existing roles: `preview`, `webhook`, `webhook_fetch`, `github`, `katex`, `reupload_emoji`, `push_bouncer` | `git grep 'role="'` |
| Public URL previews are fetched via `PreviewSession` (role `preview`) | `zerver/lib/url_preview/preview.py` |
| System senders are resolved with `get_system_bot(settings.NOTIFICATION_BOT, realm_id)`; the bot email is a `zproject/default_settings.py` constant | `zerver/lib/demo_organizations.py`, `zerver/lib/message_report.py`, `zproject/default_settings.py:443` |
| Realm permission settings are `GroupPermissionSetting` fields with a `UserGroup` FK and defaults | `zerver/models/realms.py` (e.g. `can_create_bots_group`, `can_create_public_channel_group`) |
| Audit log model is `RealmAuditLog` | `zerver/models/realm_audit_logs.py:216` |
| Secrets come from `zproject.config.get_secret` / `get_mandatory_secret`; `CAMO_KEY` is an optional secret that gates a feature | `zproject/computed_settings.py` |
| `PyNaCl` (`nacl.secret.SecretBox`) is already a dependency and is used for push-notification encryption | `pyproject.toml`, `zerver/lib/push_notifications.py:1508` |
| `defusedxml` is already a dependency; `feedparser` is not | `pyproject.toml` |
| Message fetching for a narrow is `fetch_messages(...)`, with `access_narrow` enforcing visibility | `zerver/lib/narrow.py:1434` |
| Response caching uses `cache_with_key` (Django cache) | `zerver/lib/cache.py:157` |
| Periodic jobs are management commands run by supervisor (`zulip_deliver_scheduled_messages` is the model) | `zerver/management/commands/deliver_scheduled_messages.py`, `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` |
| Deferred, non-urgent work runs in the `deferred_work` queue worker | `zerver/worker/deferred_work.py` |
| Schema changes must be safe while the previous release runs | `docs/subsystems/schema-migrations.md` |
| The latest migration is `0818_usersetting_web_right_click_opens_message_actions_menu` | `zerver/migrations/` |
| The constitution file is an unfilled template; `AGENTS.md` is the governing guidance | `.specify/memory/constitution.md` |

## Decision 1: Feed parsing library

- **Decision**: Add `feedparser` (6.x) as a runtime dependency for RSS 0.9x/2.0 and Atom 1.0. Parse JSON Feed 1.0/1.1 with the standard `json` module and a small validator in `zerver/lib/channel_feeds/parsers.py`.
- **Rationale**: `feedparser` is the de facto Python parser, tolerates malformed real-world feeds (which matters for FR-6 and the edge cases), and exposes `guid`/`id`/link/validators (`etag`, `modified`) needed by FR-2 and FR-10. It has no JSON Feed support, so that part must be ours either way.
- **Alternatives considered**:
  - Hand-written parsing with `defusedxml.ElementTree`: safer against entity expansion, but we would reimplement RSS/Atom quirks (date formats, namespaces, relative links) with high bug risk.
  - `feedgen`/`atoma`: generators or stricter parsers that reject common real-world feeds.
- **Risk and mitigation**: `feedparser` uses the stdlib XML parser, not `defusedxml`. Before merge, pass the bytes through a guard that rejects documents containing a DTD `<!ENTITY` declaration, and cover it with a test using a billion-laughs fixture. Size is already capped at 2 MB (FR-48).
- **REVIEW**: Adding a dependency changes `uv.lock`; this must be a separate commit.

## Decision 2: Polling scheduler

- **Decision**: A management command `poll_channel_feeds` that selects due feeds (`next_fetch_at <= now`, not paused) in batches and enqueues one `channel_feed_fetch` event per feed onto the `deferred_work` queue. A supervisor entry runs the command every minute, following the `deliver_scheduled_messages` pattern.
- **Rationale**: Reuses the existing queue and supervisor patterns; a per-feed event keeps one slow feed from blocking others; `next_fetch_at` in the database makes the scheduler stateless and restart-safe.
- **Alternatives considered**:
  - A long-running loop process: a new process type with its own lifecycle and monitoring.
  - Fetching inside the Django request: blocks HTTP workers for up to 10 seconds per feed.
- **Implication**: SC-002 (95% of items within interval + 2 minutes) depends on the minute cadence, so the worst-case scheduling delay is about 1 minute.

## Decision 3: Fetch route and company-network feeds

- **Decision**: Two `OutgoingSession` subclasses:
  - `ChannelFeedPublicSession`, role `channel_feed`, going through Smokescreen. This is the default route for every feed.
  - `ChannelFeedCompanyNetworkSession`, role `channel_feed_company_network`, with no proxy (`proxies={}`) and `trust_env=False` so environment proxies are ignored. It keeps the same 10 s timeout and 2 MB cap (FR-24).
- **Rationale**: FR-24 requires a different route, and the only existing route-selection mechanism is the proxy. Bypassing the proxy is the minimum change, and `trust_env=False` prevents an environment proxy from re-routing it silently.
- **Alternatives considered**:
  - A second Smokescreen role with an allowlist: attractive, but requires Smokescreen configuration in puppet, which is out of this repository's application code and cannot be verified here.
  - Allowing internal addresses in Smokescreen for every feed: rejected, since it removes SSRF protection for all feeds.
- **REVIEW (security-sensitive, per spec assumptions)**: The company-network route can make the server contact internal hosts. Mitigations in the plan: only owners and administrators may set the mark (FR-23, enforced in the server, not only in the UI); every change is audited (FR-26); the route is used only for feeds with the mark. The spec's acceptance of visible response bodies in failure notices is kept, but notices are capped at 500 characters (FR-14). A maintainer should approve this before the company-network user story (US4) is merged; the rest of the feature can proceed without it.

## Decision 4: Credential storage

- **Decision**: Encrypt usernames, passwords and header-token values with `nacl.secret.SecretBox`, keyed by a new mandatory-when-used secret `channel_feeds_credential_key` read through `get_secret`. Store ciphertext in `ChannelFeed.encrypted_credentials`. If the key is unset, the API refuses authenticated feeds (FR-30) and unauthenticated feeds are unaffected.
- **Rationale**: PyNaCl is already a dependency and is the repository's existing symmetric-encryption primitive; a key from the secrets file matches how `camo_key` and `s3_secret_key` are handled.
- **Alternatives considered**:
  - Django `SECRET_KEY`: rotating it would break every stored credential and also every session; a dedicated key keeps the blast radius small.
  - Plain-text storage: violates FR-27.
- **Key rotation**: out of scope for beta; the key name is versioned by a prefix in the ciphertext so a future rotation can add a second key.
- **Exposure rules**: serializers never emit credential fields; the edit form receives `has_secret: true`; exports (OPML) omit secrets (FR-39); audit log lists field names only (FR-22).

## Decision 5: Feed link signing and secret storage

- **Decision**: A per-user random secret stored in a new `FeedLinkSecret` model (one row per user, 32 random bytes, `secrets.token_bytes`). The link carries `user_id` plus an HMAC-SHA256 over the canonical path and format, computed with that secret, encoded as URL-safe base64. Verification uses `hmac.compare_digest`. Reset replaces the row, which invalidates all previous links (FR-35).
- **Rationale**: Resetting a per-user secret gives FR-35 directly. Using the user's API key would couple feed links to API-key rotation and expose the API key's usage on the wire, so a separate secret is cleaner.
- **Alternatives considered**:
  - HMAC keyed by a server secret plus user id: reset would not work, since it cannot change per user without storing something.
  - Reusing `user_profile.api_key`: rejected above.
- **Public views**: for web-public channels and topics the link has no signature (FR-37). These are served by a separate route with no user.

## Decision 6: Feed link rendering and caching

- **Decision**: The rendered Atom/JSON body is cached with `cache_with_key` for 300 seconds. The cache key is `(realm_id, narrow canonical string, format)` for web-public views, and additionally `user_profile_id` for every other view. The rendered body includes the 50 newest messages via `fetch_messages` with the user's access rules. Conditional requests use `ETag` derived from the newest message id and last edit timestamp of the set, and return 304 when unchanged (FR-47).
- **Rationale**: SC-007 requires reuse across readers, which is only safe when the content is identical for all readers. Web-public views satisfy that. For user-scoped views (mentions, DMs, private topics) the same narrow yields different messages per user, so caching per user keeps FR-38 true without sharing rows across users.
- **Trade-off**: SC-007's "hundreds of readers" benefit applies to web-public and channel views shared by many readers of the same user; private per-user views get reuse only across that user's own readers. Recorded here so SC-007 can be re-scoped if needed.
- **Invalidation**: none beyond TTL, as FR-46 and the spec's polling-freshness assumption accept up to 5 minutes of staleness.

## Decision 7: Notice and item deduplication

- **Decision**: `ChannelFeedItem` rows, unique on `(channel_feed_id, item_key_hash)`, where `item_key_hash` is SHA-256 of the item guid/id, falling back to the link (FR-2). A row is written before a message is posted, inside a transaction together with the message send for that item, so a crash cannot produce a repost.
- **Consecutive failures**: stored on the feed; one notice is posted when the count reaches 3 and `failure_notice_message_id` is unset; the notice is edited (not re-posted) at 7 days when the feed is paused (FR-15). A success clears the count and the notice reference.
- **Rationale**: Unique constraint gives the no-repost guarantee even under concurrent fetches; the notice reference enforces "one notice per streak".

## Decision 8: Feed bot identity

- **Decision**: A new system bot, `FEED_BOT = "feed-bot@zulip.com"`, added to `zproject/default_settings.py` beside `NOTIFICATION_BOT`, and created per realm in the same way as the notification bot. Posts use `get_system_bot(settings.FEED_BOT, realm_id)`.
- **Rationale**: Matches FR-16 and the spec's "Existing systems reused" assumption. A realm migration creates the bot for existing realms (see Decision 10).
- **Alternatives considered**: sending as `NOTIFICATION_BOT`: mixes feed posts with operational notices and makes filtering impossible for users.
- **Avatar**: uses the existing system-bot avatar mechanism in `zerver/lib/avatar.py`; a new avatar asset is a product decision, so the default bot avatar is used at beta.

## Decision 9: Authorization for "Who can add feeds" and feed management

- **Decision**: A new realm setting `can_add_feeds_group` (`GroupPermissionSetting`, default: members; `allow_everyone_group=False`; guests excluded by default), following the existing `can_create_*` settings. Feed management (edit, pause, delete) is checked by a single function `can_manage_channel_feed(user, feed)` returning true for the creator, owners/administrators, or a user subscribed to the feed's channel (FR-19).
- **Rationale**: Reuses the group-permission machinery and its API surface, so the setting appears in realm settings with no custom UI plumbing.
- **Note**: "subscribed to the channel" uses the current subscription, so a feed becomes manageable only by those who can currently see the channel. This is the spec's stated rule.

## Decision 10: Schema and migration plan

- **Decision**: Three migrations, each safe with the previous release running (`docs/subsystems/schema-migrations.md`):
  1. Expand: add `ChannelFeed`, `ChannelFeedItem`, `FeedLinkSecret` tables; add realm field `can_add_feeds_group` with a nullable FK; no data changes.
  2. Data: create the feed bot for each existing realm (via a management-command-backed helper, not a long migration), and backfill `can_add_feeds_group` default group.
  3. Constraints: make the realm FK non-null after backfill, if needed.
- **Rationale**: Follows the zero-downtime rules; keeps the data step out of schema DDL.
- **REVIEW**: Migrations need maintainer review under AGENTS.md ("Database migrations are needed" is a pause-for-discussion trigger). The plan records this; implementation of migrations should wait for that confirmation.

## Decision 11: Plan gating and server switch

- **Decision**:
  - Server-wide switch: `CHANNEL_FEEDS_ENABLED` in `zproject/default_settings.py`, overridable in `prod_settings.py`. When off, the feed API, feed-link routes and UI entry points are absent (FR-42).
  - Plan gating (Standard and Plus on Zulip Cloud; all self-hosted plans, FR-44): implemented as a helper that checks `realm.plan_type` against the existing `PLAN_TYPE_*` constants. Exactly which Cloud plans map to "Standard" and "Plus" is a product question; the helper will treat `PLAN_TYPE_STANDARD` and `PLAN_TYPE_STANDARD_FREE` as Standard and will be revisited with the billing owner.
- **REVIEW**: Plan mapping is a product decision; not verified against billing code in this step.

## Decision 12: Audit log

- **Decision**: New `RealmAuditLog` event types for feed create, update (with changed field names), pause, resume, delete and company-network mark changes (FR-22, FR-26). Event extra data holds field names and the feed id, never values of secrets.
- **Rationale**: The existing audit log is reused (spec assumption).

## Decision 13: Import and export

- **Decision**: OPML 2.0 is generated and parsed with `defusedxml` (parsing) and `xml.etree`/manual writer (generation). Matching is by channel name (FR-40); unmatched feeds go to the channel chosen at import. Authenticated feeds import paused with `needs_secret=true` (FR-41).
- **Rationale**: `defusedxml` is already a dependency, and parsing untrusted OPML files is exactly the case it exists for.
- **Scope**: GA, not beta (spec assumptions). Not planned in beta tasks.

## Decision 14: Constitution gates

- **Decision**: The constitution is an unfilled template, so the gates in `plan.md` derive from `AGENTS.md` (tests for every change, commit discipline, no migrations without review, security review for security-sensitive paths, help center and API docs for user-facing changes).
- **Recorded in**: [plan.md](plan.md) Constitution Check.

## Alternatives rejected at the feature level

- A separate feeds service: contrary to the monolith structure in `docs/subsystems/directory-structure.md`, and it would need its own auth.
- Using a third-party RSS-to-Zulip bridge: does not satisfy FR-16 (bot-owned posting) or FR-38 (access control).

## Implementation decisions

Recorded during `/speckit-implement`, where the work showed that a planned decision needed a change or a choice the plan left open. Each one names the decision it refines.

- **Feed Bot placement (refines Decision 8).** `NOTIFICATION_BOT` is a cross-realm bot in the internal realm, and `get_system_bot` looks bots up by email across the server. The Feed Bot therefore cannot use `get_system_bot`. It is a realm-internal bot in `REALM_INTERNAL_BOTS`, with the same email in every realm, and it is looked up with `get_user(settings.FEED_BOT, realm)`.
- **Feed Bot backfill (refines Decision 10).** Existing realms get the Feed Bot from the existing `create_realm_internal_bots` management command, which runs `create_if_missing_realm_internal_bots`. No data migration creates bots. Operators must run it when upgrading. REVIEW: maintainer confirms this upgrade step.
- **Migrations (refines Decision 10).** `0819_channel_feeds` creates the three tables and a nullable `Realm.can_add_feeds_group`. `0820_set_default_value_for_can_add_feeds_group` sets the members group on existing realms. `0821_channel_feeds_constraints` makes the column non-null. Migration 0821 is needed, so T009 applies. REVIEW: maintainer confirms the migrations.
- **Topic renames (resolves Notes, item 3; FR-34).** Topic narrows are name-based, so a feed link to a topic stops matching when the topic is renamed. Channel, starred, mentions and direct-message links are id-based and survive renames. The limit is documented in the help center. FR-34 is not met for topic links. REVIEW: maintainer decides whether to accept this or to key topic links on a stable message anchor.
- **Feed link views (refines the contract).** Links are offered for channel, topic, `is:starred`, `is:mentioned` and direct-message views. Search and all-messages views return 400 and are not offered in this slice.
- **Feed link cache (refines Decision 6).** The cache key includes a fingerprint of the user's current subscriptions, so leaving a channel removes its messages from the feed at once. Edits and deletions appear within the 300 s cache window (FR-46).
- **Feed link canonical path.** Each narrow segment is percent-encoded once in the canonical path, and the URL encodes the canonical path once more. A topic containing "/" therefore survives the web server's own decoding. The signature covers the canonical path.
- **Failure notice after seven days (refines Decision 7).** The notice is edited through `check_update_message`. Realm message edit limits can refuse that edit, so the feed posts a follow-up notice in the same topic instead.
- **Create without a name.** The feed name defaults to the URL host on the server. The web form sends the preview title.
- **Plan gating (Decision 11).** `PLAN_TYPE_LIMITED` (Cloud free) is refused. Self-hosted, Standard, Standard free and Plus are allowed.
- **Initial fetch.** A feed's first successful fetch posts its three newest items and records the rest as seen. A feed with no recorded items is treated as new, so an initial failure does not change the rule.
- **Scheduling the poller (refines Decision 2).** `poll_channel_feeds` is one-shot, so it runs from cron through `zulip::cron` in `app_frontend_once.pp`, not from a supervisor program. The cron output goes to `/dev/null`, as for the other `zulip::cron` jobs.
- **Server switch gates posting.** While `CHANNEL_FEEDS_ENABLED` is off, the poller enqueues nothing and the fetch worker drops events queued earlier. Feeds resume on the next poll after the switch is turned back on.
- **OPML export and import (Decision 13).** Export returns the OPML document inside a JSON `opml` field, so the endpoint follows the API's JSON success shape. Import takes the document as the `opml` form field and a `fallback_stream_id`, and returns `created` and `skipped` lists. Channel matching is by exact channel name. An entry with credentials is created paused with `needs_secret` set; it is skipped with a reason when the credential key is not configured, because the import cannot encrypt anything without it.
- **Company-network mark is audited on create (FR-26).** Creating a feed with the mark set writes the same `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` entry as a later change.
- **Feed Bot is a realm member (refines Decision 8).** The Feed Bot is created with the other realm-internal bots, which `bulk_create` adds to the members and full-members system groups. Existing internal bots behave the same way, so the feed bot is counted in those groups.
- **Blocked: RSS migration (US10).** The RSS integration help page is not in this repository. Its source is `integrations/rss/doc.md` in the external `python-zulip-api` package that `.venv` installs. The migration action also needs the list of feed addresses the `zulip_rss` bot polls. That list lives in the bot's own configuration file, which the server cannot read. Both need a design decision before implementation.
- **Blocked: OPML import and export page in the web app (US9, FR-43).** The server endpoints are implemented. The organization settings page and its visual check are not.
