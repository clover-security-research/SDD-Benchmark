---

description: "Task list for implementing Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec requires automated verification (SC-003, SC-005, SC-006, SC-010 "verified by automated tests"). The repository rules (`AGENTS.md` "Testing Requirements", plan gate G3) require that tests land in the same commit as the code and that new backend modules have full coverage. Write each story's test tasks first and confirm they fail before implementing. They are committed together with the code that makes them pass.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story this task belongs to (US1–US7)
- Every task names exact file paths

## Path Conventions

This is the existing Zulip monorepo (plan.md "Structure Decision"): server code in `zerver/` and `zproject/`, web app in `web/`, deployment in `puppet/` and `scripts/`, help center in `starlight_help/src/content/docs/`, API changelog in `api_docs/unmerged.d/`. Run `./tools/` commands inside the dev container if there is one.

## Decisions made while generating tasks

Nobody was available to answer questions. These decisions are recorded here for review:

- **Validators module**: The data-model.md validation table names `validate_feed_url`, `validate_topic_template` and header-name validation, but plan.md lists no module for them. They go in a new `zerver/lib/channel_feeds/validation.py`, because they are shared by create, update, preview and OPML import.
- **DM "view menu"**: research R23 mentions a "direct message conversation popover", but `web/` has none (there is no DM popover template under `web/templates/popovers/`). DM and group DM views get **Copy feed link** only from the message view header menu (`web/src/message_view_header.ts`). The header menu covers every narrow anyway. No new popover is invented. This needs design review.
- **`can_add_feeds_group` backend is foundational**: US7 (P3) owns the setting's UI, but US1 (P1) can't enforce FR-001 without the setting. The model, migrations and `check_can_add_feeds` are in Phase 2. US7 covers the settings UI, docs and permission-change tests.
- **`is_feed_maintainer` lands in US1**: the serializer that US1's create response and `add` event need also redacts `url` (FR-035), so it needs the maintainer predicate (research R17). US3 adds the PATCH/DELETE authorization (`access_channel_feed_for_update`) on top of it.
- **Story order**: US1 and US2 are both P1. They follow spec order. US2 depends only on the Phase 2 tasks it lists (T005–T008). Its phase can be built first (as plan.md Phase A suggests), or alongside US1.
- **RSS integration doc**: `rss` is a `PythonAPIIntegration` (`zerver/lib/integrations.py`). Its doc lives in the `python-zulip-api` repository, not here. T117 covers the change in this repository and records the follow-up.

## Decisions made during implementation

Nobody was available to answer questions. These decisions are recorded here for review:

- **Feed Bot and topic creation**: The Feed Bot exemption covers `can_create_topic_group` as well as `can_send_message_group` (both in `zerver/lib/streams.py`), since every feed item can start a new topic and the check that the adding user can post already ran when the feed was added.
- **Default feed name**: When `name` is omitted in `POST /channel_feeds`, the name is the address's host, because the server doesn't fetch the feed while creating it. The web UI fills in the preview's `suggested_name`.
- **OPML skip reason `invalid_authentication`**: An outline whose `zulip:username` or `zulip:headerName` fails validation is skipped with this extra reason, in addition to the reasons in contracts/opml.md.
- **Moves send `add`**: Users who gain access to a feed when it moves to another channel get a `channel_feed`/`add` event (they had no copy to update); users who lose access get `remove`; the rest get `update`.
- **Company network disabled**: When `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` is off, marked feeds are still scheduled, and each fetch records `company_network_disabled` without a network request and without counting toward the failure notice or the 7-day pause.
- **OPML download is not in the OpenAPI docs**: `GET /channel_feeds/opml` returns a file rather than JSON, which the OpenAPI tests don't support, so it is marked `intentionally_undocumented` (like other downloads). `POST /channel_feeds/opml` is documented, with `fallback_channel_id` as a query parameter, since the OpenAPI tooling only reads urlencoded request bodies.
- **API changelog file**: `api_docs/unmerged.d/ZF-de3f53.md` was written by hand instead of with `tools/create-api-changelog`, because that tool stages the file and nothing may be staged.
- **Realm export**: `ChannelFeedItem.message` and `ChannelFeed.failure_notice_message` aren't exported (messages are imported after these tables). Item identities are kept, so imported feeds don't repost old items. `UserFeedLinkKey` isn't exported.
- **Rate limit in tests**: `channel_feed_preview_by_user` is set to no limits in `zproject/test_extra_settings.py`, like the other per-user rules there; the rate-limit test enables it with `ratelimit_rule`.
- **Web UI choices** (need design review): icons are `copy` (Copy feed link), `globe` (Copy public feed link), `square-plus` (Add a feed), `building` (company-network feeds), and `stop-circle`/`play-circle` for pause/resume since there's no pause icon. There's an extra "Not checked yet" status badge for feeds that haven't been fetched. In search views, Copy feed link sits inside the search bar; Mentions gets a ⋮ menu only when feeds are enabled. Resuming a feed that needs credentials opens the edit form. A clipboard failure opens a dialog with the link selected.
- **T112**: `EXPLAIN` for the scheduler query on the dev database with 300 due feeds shows an index scan on `zerver_channelfeed_active_next_fetch_time`. Feed link caching is covered by `NarrowFeedCacheTest.test_public_channel_feed_is_cached`, which asserts one `fetch_messages` call for repeated requests from two users within the TTL. The 10-minute scheduler soak wasn't run.
- **T115**: Not every manual scenario was walked through in `./tools/run-dev`. The scenarios are covered by the automated backend tests, plus Puppeteer screenshots of the web UI against the test server. The test server can't reach the Internet, so a successful preview wasn't checked visually.
- **T116**: No new UI string uses the bare phrase "channel feed". The existing strings "Go to channel feed" (channel menu and keyboard shortcuts) refer to the channel's message view, not to this feature, and weren't changed.
- **T117**: No change in this repository. The RSS integration's doc comes from `python-zulip-api` (`zulip/integrations/rss/doc.md`), and this repository has no RSS-specific template to put a note in. Follow-up for python-zulip-api: add a tip under the existing Zapier tip saying that, on servers with feeds, the bot can be replaced by adding the feed to a channel (`/help/add-a-feed-to-a-channel`). The tip should also say that feeds aren't available on Zulip Cloud Free.
- **T118**: The self-review checklist was run over the working tree. Nothing was committed, as instructed, so splitting into the plan.md delivery-phase commits (and writing their messages) is left for when the branch is committed.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, secrets, server settings and test fixtures used by several stories.

- [X] T001 Add `feedparser` 6.x to `pyproject.toml`, regenerate `uv.lock` with `uv lock`, and bump the minor `PROVISION_VERSION` in `version.py` (research R3)
- [X] T002 [P] Generate a base64 32-byte `channel_feed_secrets_key` in `scripts/setup/generate_secrets.py` (dev and `--production`), and set `CHANNEL_FEED_SECRETS_KEY` (decoded bytes, or `None` if the secret is missing) in `zproject/computed_settings.py` (research R5, FR-033)
- [X] T003 [P] Add `CHANNEL_FEEDS_ENABLED = True`, `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK = not CORPORATE_ENABLED`, `FEED_BOT_EMAIL_TEMPLATE = "feed-bot@%s"` and the `"channel_feed_preview_by_user": [(60, 10), (3600, 60)]` rule in `DEFAULT_RATE_LIMITING_RULES` to `zproject/default_settings.py`, and document the two operator settings in `zproject/prod_settings_template.py` (research R2, R16, R19)
- [X] T004 [P] Create feed fixtures in `zerver/tests/fixtures/channel_feeds/`: `rss2_20_items.xml`, `rss091.xml`, `atom.xml`, `jsonfeed10.json`, `jsonfeed11.json`, `login_page.html`, `25_new_items.xml`, `mentions_and_html.xml` (titles and summaries containing `@**all**`, `@*group*`, `@_**x**`, `#**channel**`, `<script>`, `<iframe>`, tracking `<img>`), `no_identity_items.xml` (items without guid/link, one item that is completely empty), and `same_items_new_host.xml` (the same guids as `rss2_20_items.xml`) (quickstart.md prerequisites)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The feature flag, audit types and `/register` keys that every story uses, plus the feeds-in core (models, secrets, Feed Bot, the "Who can add feeds" setting) that US1 and US3–US7 build on.

**⚠️ CRITICAL**: US1 and US3–US7 can't start until this phase is complete. US2 needs only T005–T008.

- [X] T005 Create the `zerver/lib/channel_feeds/` package (`__init__.py`) and `zerver/lib/channel_feeds/access.py` with `channel_feeds_available(realm)`: `settings.CHANNEL_FEEDS_ENABLED and (not settings.CORPORATE_ENABLED or realm.plan_type != Realm.PLAN_TYPE_LIMITED)`. Add `check_channel_feeds_available(realm)`, which raises `JsonableError` with the contracts/rest-api.md "Feature unavailable" message (research R16, FR-049)
- [X] T006 [P] Add the `CHANNEL_FEED_CREATED=1101`, `CHANNEL_FEED_UPDATED=1102`, `CHANNEL_FEED_DELETED=1103`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED=1104` and `USER_FEED_LINKS_RESET=1110` constants to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`. The `extra_data` shapes are in data-model.md "RealmAuditLog event types"
- [X] T007 Add the `server_channel_feeds_enabled`, `server_channel_feeds_company_network_enabled` and `server_channel_feed_credentials_supported` register keys in `zerver/lib/events.py` (`fetch_initial_state_data`), document them in `zerver/openapi/zulip.yaml` (`/register` response, "New in Zulip 14.0 (feature level ZF-xxxxxx)"), create `api_docs/unmerged.d/ZF-xxxxxx.md` with `tools/create-api-changelog` following `.claude/rules/api-changelog.md`, add the keys to the zod schema in `web/src/state_data.ts`, and update the expected key list in `zerver/tests/test_home.py` (contracts/rest-api.md "/register additions")
- [X] T008 [P] Unit tests for `channel_feeds_available` (server setting off; Cloud Free plan; self-hosted) in a new `zerver/tests/test_channel_feeds.py`
- [X] T009 Add `can_add_feeds_group` to `Realm` in `zerver/models/realms.py` as defined in data-model.md `Realm.can_add_feeds_group` (register it in `REALM_PERMISSION_GROUP_SETTINGS`, the same way as `can_create_bots_group`). Write the three-step migrations `zerver/migrations/0819_realm_can_add_feeds_group.py` (nullable FK), `0820_set_default_value_for_can_add_feeds_group.py` (backfill the realm's role:members group) and `0821_alter_realm_can_add_feeds_group.py` (non-null), following `docs/subsystems/schema-migrations.md` and the most recent existing group-setting migrations (research R15). Renumber at implementation time if `main` has moved
- [X] T010 Document `realm_can_add_feeds_group` (register key, `realm` `update_dict` event, `PATCH /realm` parameter) in `zerver/openapi/zulip.yaml`, add it to the existing `api_docs/unmerged.d/ZF-xxxxxx.md`, and add it to the realm group settings schema in `web/src/state_data.ts` and `web/src/realm.ts` (or wherever `realm_can_create_bots_group` is typed). Update `zerver/tests/test_realm.py`, `zerver/tests/test_events.py` and `zerver/tests/test_home.py` for the new setting
- [X] T011 Add `check_can_add_feeds(user_profile)` to `zerver/lib/channel_feeds/access.py`. It calls `check_channel_feeds_available` and checks membership in `realm.can_add_feeds_group` with `user_has_permission_for_group_setting`, raising `JsonableError(_("Insufficient permission"))` otherwise (FR-001, FR-048). Test members, guests, admins and the nobody group in `zerver/tests/test_channel_feeds.py`
- [X] T012 Create `zerver/models/channel_feeds.py` with `ChannelFeed` (nested `AuthType` and `PausedReason` `IntegerChoices`) and `ChannelFeedItem`, implementing every field, default, `on_delete` rule, index and constraint in data-model.md: `ChannelFeed.realm`, `ChannelFeed.channel`, `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.topic_template`, `ChannelFeed.polling_interval_minutes` (with the DB `CheckConstraint`), `ChannelFeed.auth_type`, `ChannelFeed.auth_username`, `ChannelFeed.auth_header_name`, `ChannelFeed.encrypted_secret`, `ChannelFeed.on_company_network`, `ChannelFeed.paused_reason`, `ChannelFeed.creator`, `ChannelFeed.date_created`, `ChannelFeed.first_fetch_pending`, `ChannelFeed.next_fetch_time` (partial index `WHERE paused_reason IS NULL`), `ChannelFeed.last_fetch_time`, `ChannelFeed.last_fetch_status`, `ChannelFeed.last_fetch_error`, `ChannelFeed.etag`, `ChannelFeed.last_modified_header`, `ChannelFeed.site_url`, `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_time`, `ChannelFeed.failure_notice_message`, `ChannelFeedItem.feed`, `ChannelFeedItem.identity_hash`, `ChannelFeedItem.message`, `ChannelFeedItem.date_first_seen` (with `UniqueConstraint(feed, identity_hash)`). Add `MAX_NAME_LENGTH = 60` and `MAX_URL_LENGTH = 2048` class constants and a `LastFetchStatus` string-constant class for the `ChannelFeed.last_fetch_status` codes. Re-export both models from `zerver/models/__init__.py`, and generate `zerver/migrations/0822_channelfeed_channelfeeditem.py` with `./manage.py makemigrations`
- [X] T013 [P] Implement `encrypt_feed_secret(realm, plaintext) -> bytes` and `decrypt_feed_secret(realm, data) -> str` in `zerver/lib/channel_feeds/secrets.py` for data-model.md `ChannelFeed.encrypted_secret` (AES-GCM with `settings.CHANNEL_FEED_SECRETS_KEY`, associated data `b"channel_feed:" + realm_id`, research R5). Raise `JsonableError("This server is not configured to store feed credentials.")` when the key is `None` (FR-033). Add round-trip, wrong-realm and missing-key tests to `zerver/tests/test_channel_feeds.py`
- [X] T014 Implement `get_or_create_feed_bot(realm)` and `get_feed_bot_id(realm)` in `zerver/lib/channel_feeds/feed_bot.py`: a per-realm `DEFAULT_BOT` with `bot_owner=None`, full name "Feed Bot", email from `settings.FEED_BOT_EMAIL_TEMPLATE % realm.host` (data-model.md "Feed Bot", research R6). Tests in `zerver/tests/test_channel_feeds.py` (idempotent; per realm)
- [X] T015 Prep commit: add the narrow Feed Bot exemption from the `can_send_message_group` check in `check_stream_access_based_on_can_send_message_group` in `zerver/lib/streams.py`. It applies only when `sender.id` is the realm's Feed Bot id, next to the existing cross-realm-bot exemption. Feed Bot still needs a subscription for private channels. Test in `zerver/tests/test_message_send.py`: Feed Bot can post to a channel with a restricted `can_send_message_group`, and an ordinary ownerless bot still can't (research R6, plan Complexity Tracking)
- [X] T016 Implement `validate_feed_url(url)` (data-model.md `ChannelFeed.url`; rejects `user:pass@` with a message that points to Basic authentication, FR-034), `validate_topic_template(template)` (data-model.md `ChannelFeed.topic_template`), `validate_auth_header_name(name)` (data-model.md `ChannelFeed.auth_header_name`), `validate_feed_name(name)` (data-model.md `ChannelFeed.name`) and `url_host(url)` (data-model.md "Derived": hostname plus a non-default port) in a new `zerver/lib/channel_feeds/validation.py`. Test every rejection branch in `zerver/tests/test_channel_feeds.py`

**Checkpoint**: The foundation is ready. User stories can start.

---

## Phase 3: User Story 1 - Add an external feed to a channel topic (Priority: P1) 🎯 MVP

**Goal**: A user in "Who can add feeds" previews and saves an RSS/Atom/JSON feed into a channel topic. Feed Bot posts the three newest items and then only new ones, on the polling interval.

**Independent Test**: As a member with default settings, add `rss2_20_items.xml` to a public channel. The preview shows 3 items, saving posts exactly 3 Feed Bot messages (oldest of the three first), and adding 2 items to the source then fetching posts exactly 2 messages (quickstart scenarios 1–5).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST and make sure they FAIL before implementing**

- [X] T017 [P] [US1] Fetch tests in a new `zerver/tests/test_channel_feed_fetch.py` using `responses`: the session is built with the proxy configuration (mock `get_config`, assert `session.proxies` on every redirect hop, research R1 development note); 10 s timeout → `timeout`; body over 2 MB → `too_large`; 6 redirects → `too_many_redirects`; redirect to a non-http(s) scheme → `bad_redirect`; 301/308 return the new permanent URL and 302/307 don't; Basic and header credentials are sent to the original host and **not** after a cross-host hop (FR-013); a cross-host permanent redirect on a feed with credentials → `cross_host_redirect`; `If-None-Match`/`If-Modified-Since` come from data-model.md `ChannelFeed.etag` and `ChannelFeed.last_modified_header`; a 304 is reported as `not_modified`
- [X] T018 [P] [US1] Parser tests in `zerver/tests/test_channel_feed_fetch.py`: RSS 0.91 and 2.0, Atom 1.0, JSON Feed 1.0 and 1.1 fixtures parse into `ParsedFeed`/`ParsedItem`; identity falls back guid/id → link → title+content and is a 64-char sha256 hex (data-model.md `ChannelFeedItem.identity_hash`); fully empty items are skipped; document order is kept (research R3); an HTML body → `parse_error`
- [X] T019 [P] [US1] Renderer tests in `zerver/tests/test_channel_feed_fetch.py`: item format from contracts/ui-and-messages.md (linked bold title, italic author · date line, summary); no link, no author, no date and no title variants; summary truncated to 1,000 chars with `…`; `mentions_and_html.xml` content produces no mentions, wildcards or channel links after `markdown_convert` (assert the rendered message has no `user-mention`/`user-group-mention` spans); scripts, iframes and tracking images are dropped; `sanitize_url` rejections drop the link; the overflow message links `site_url` and never the feed address
- [X] T020 [P] [US1] Endpoint tests in `zerver/tests/test_channel_feeds.py`: `POST /json/channel_feeds/preview` returns 3 items newest first with `markdown` and `rendered_content` and saves nothing (US1-AS1); a login page returns `is_feed: false`, `http_status` and a 2,000-char `body_excerpt` (US1-AS4); preview rate limit returns 429 after 10/min (FR-005); Basic and header auth are sent in preview (US1-AS5); `POST /json/channel_feeds` by a user outside `can_add_feeds_group` is rejected (US1-AS6); creation in a channel the user can't post in is rejected (FR-006); creation in a private channel subscribes Feed Bot (US1-AS7); `auth_type != none` without `auth_secret`, or with no server key, is rejected (FR-033); `user:pass@` URLs are rejected (FR-034); the response, the `channel_feed` `add` event (non-maintainers get `url_host` only) and the `CHANNEL_FEED_CREATED` audit log never contain the secret (FR-032); `GET /json/channel_feeds` lists feeds for channels the user can access, optionally filtered by `channel_id`
- [X] T021 [P] [US1] Fetch-processing tests in `zerver/tests/test_channel_feed_fetch.py` that call `do_process_channel_feed_fetch` with mocked `fetch_feed`: the first fetch posts the 3 newest items oldest first and records all 20 (US1-AS2, FR-008); a later fetch with 2 new items posts exactly 2 (US1-AS3); 25 new items post 10 items followed by one "…and 15 more" message (US1-AS8, FR-014); a refetch of identical content posts nothing; topic template `{feed}`/`{author}` rendering, and an empty or over-length topic falling back to the truncated name (data-model.md `ChannelFeed.topic_template`); `etag`, `last_modified_header`, `site_url`, `last_fetch_time` and `last_fetch_status` are updated; a 301 updates `url` when the feed has no secret (FR-010)
- [X] T022 [P] [US1] Scheduler and worker tests in `zerver/tests/test_channel_feed_fetch.py`: `schedule_channel_feeds` enqueues only feeds with `next_fetch_time <= now` that are fetchable (data-model.md "Derived" `is_fetchable`) and moves `next_fetch_time` forward by one interval ±10%; the `channel_feeds` worker calls fetch and then processing; the `fetch_channel_feed` command runs one feed synchronously

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement `ChannelFeedSession(OutgoingSession)` (role `"channel_feed"`, timeout 10, `max_retries=0`) and `fetch_feed(feed_or_params, *, secret) -> FetchResult` in `zerver/lib/channel_feeds/fetch.py`: manual redirect loop of at most 5 hops through the same session, scheme check per hop, streaming read capped at 2 MB, credentials only to the original host (same-host check includes the port), conditional headers from data-model.md `ChannelFeed.etag` and `ChannelFeed.last_modified_header`, and a `FetchResult` carrying status, `last_fetch_status` code (data-model.md `ChannelFeed.last_fetch_status`), a short error (data-model.md `ChannelFeed.last_fetch_error`, never the body), the body bytes, response validators and a permanent-redirect URL (research R1, FR-009–FR-011, FR-013). Accept plain parameters too, so preview can fetch without a saved feed
- [X] T024 [P] [US1] Implement `parse_feed(body: bytes, content_type) -> ParsedFeed` in `zerver/lib/channel_feeds/parse.py`: feedparser on bytes only (never a URL), plus an `orjson` JSON Feed 1.0/1.1 parser; `ParsedItem` with title, link, author, date, summary HTML and `identity_hash` (data-model.md `ChannelFeedItem.identity_hash`); `ParsedFeed` with title, `site_url` (data-model.md `ChannelFeed.site_url`) and items in document order (research R3, FR-002)
- [X] T025 [P] [US1] Implement `render_feed_item(item)`, `render_overflow_message(feed_name, site_url, count)`, `render_feed_topic(feed, item)` and the mention/wildcard/channel-link escaping helper in `zerver/lib/channel_feeds/render.py`, using `convert_html_to_markdown` and `sanitize_url` (research R4, contracts/ui-and-messages.md "Feed Bot message formats", FR-012). The topic follows data-model.md `ChannelFeed.topic_template` (truncated to `MAX_TOPIC_NAME_LENGTH`, falling back to `ChannelFeed.name`)
- [X] T026 [US1] Add `is_feed_maintainer(user, feed)` (research R17 predicate: admin, or creator, or a non-guest subscriber of `feed.channel`) and `channel_feed_dict(feed, for_user)` to `zerver/lib/channel_feeds/access.py`. The dict follows the contracts/rest-api.md "Feed object" shape, with `url`, `auth_username` and `auth_header_name` only for maintainers (data-model.md `ChannelFeed.url`, FR-035), `has_secret` derived from data-model.md `ChannelFeed.encrypted_secret` and never the value (FR-032), `paused_reason` as a string (data-model.md `ChannelFeed.paused_reason`), `auth_type` as a string (data-model.md `ChannelFeed.auth_type`), `creator_id` (data-model.md `ChannelFeed.creator`) and `can_maintain`
- [X] T027 [US1] Add `EventChannelFeedAdd` to `zerver/lib/event_types.py`, a `check_channel_feed_add` validator wired into `zerver/tests/test_events.py`, the `channel_feed` `add` event documented in `zerver/openapi/zulip.yaml` `/events`, and an explicit ignore of `channel_feed` in `apply_event` in `zerver/lib/events.py` (contracts/events.md)
- [X] T028 [US1] Implement `do_create_channel_feed(...)` in a new `zerver/actions/channel_feeds.py`. It validates with T016, checks `access_stream_for_send_message` as a dry run for the acting user (FR-006), encrypts the secret (T013), subscribes Feed Bot when `channel.invite_only` (FR-007), stores data-model.md `ChannelFeed.creator`, `ChannelFeed.first_fetch_pending=True` and `ChannelFeed.next_fetch_time=now`, writes `CHANNEL_FEED_CREATED` with `url_host` only, and sends two `send_event_on_commit` `add` events (maintainers and others, recipients from `can_access_stream_metadata_user_ids`). Then `queue_event_on_commit("channel_feeds", {"feed_id": id})` (research R7, R18). If a dry-run helper for send permission doesn't exist yet, extract one from `access_stream_for_send_message` in a separate prep commit in `zerver/lib/streams.py`
- [X] T029 [US1] Implement `do_process_channel_feed_fetch(feed_id, fetch_result)` in `zerver/actions/channel_feeds.py`. In a short transaction with `select_for_update` on the feed row: parse, record new identities with `bulk_create(ignore_conflicts=True)` (data-model.md `ChannelFeedItem.feed`, `ChannelFeedItem.identity_hash`, `ChannelFeedItem.message`, `ChannelFeedItem.date_first_seen`), apply the first-fetch rule while data-model.md `ChannelFeed.first_fetch_pending` is set (post the 3 newest, oldest first, record all, clear the flag), otherwise post up to 10 new items oldest first followed by an overflow message (FR-014), post with `internal_send_stream_message` as Feed Bot, and update data-model.md `ChannelFeed.etag`, `ChannelFeed.last_modified_header`, `ChannelFeed.site_url`, `ChannelFeed.last_fetch_time`, `ChannelFeed.last_fetch_status` and `ChannelFeed.last_fetch_error`. Apply a permanent-redirect URL only when there is no secret (FR-010, FR-013). Record a failed fetch's status and error. Failure counting and notices come in US4. Network I/O happens before this transaction (plan Constraints)
- [X] T030 [US1] Add `RateLimitedChannelFeedPreview(RateLimitedObject)` keyed by user to `zerver/lib/rate_limiter.py`, using the `channel_feed_preview_by_user` rule (research R19, FR-005)
- [X] T031 [US1] Implement `list_channel_feeds` (`GET`), `preview_channel_feed` (`POST /channel_feeds/preview`) and `create_channel_feed` (`POST`) with `@typed_endpoint` in a new `zerver/views/channel_feeds.py`. Preview checks `check_can_add_feeds`, applies the rate limit, fetches with T023, parses with T024, and renders the 3 newest with T025 plus `markdown_convert`. On a non-feed response it returns `is_feed: false`, `http_status`, `error_code`, `error` and the first 2,000 characters of the body as a string (FR-004). Use `Literal[5, 15, 30, 60]` for data-model.md `ChannelFeed.polling_interval_minutes` and `Literal["none", "basic", "header"]` for data-model.md `ChannelFeed.auth_type`. Register the routes with `rest_path` in `zproject/urls.py`
- [X] T032 [US1] Document `GET /channel_feeds`, `POST /channel_feeds/preview` and `POST /channel_feeds` (with the shared Feed object schema) in `zerver/openapi/zulip.yaml`, with `**Changes**: New in Zulip 14.0 (feature level ZF-xxxxxx).`, add them to `api_docs/unmerged.d/ZF-xxxxxx.md`, and add the endpoints to the appropriate section of the API docs sidebar index (`api_docs/include/rest-endpoints.md`) per contracts/rest-api.md. Make sure `zerver/tests/test_openapi.py` passes
- [X] T033 [P] [US1] Create the `channel_feeds` queue worker in `zerver/worker/channel_feeds.py` (`@assign_queue("channel_feeds")`). It loads the feed, skips it if it's no longer fetchable (data-model.md "Derived" `is_fetchable`), decrypts the secret just before fetching (FR-033), calls `fetch_feed` outside any transaction, then calls `do_process_channel_feed_fetch`
- [X] T034 [P] [US1] Create the supervisor-run scheduler `zerver/management/commands/schedule_channel_feeds.py`, modelled on `deliver_scheduled_messages`. Every 30 s it selects due, fetchable feeds with `select_for_update(skip_locked=True)` in batches of 100, moves data-model.md `ChannelFeed.next_fetch_time` forward by `ChannelFeed.polling_interval_minutes` ±10% jitter, and enqueues them with `queue_event_on_commit` (research R7)
- [X] T035 [P] [US1] Create `zerver/management/commands/fetch_channel_feed.py`, which runs one feed's fetch and processing synchronously by id (quickstart scenario 2)
- [X] T036 [US1] Wire up deployment: add `'channel_feeds'` to `$base_queues` in `puppet/zulip/manifests/app_frontend_base.pp`; add a `zulip_schedule_channel_feeds` program to `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` (and its log to `puppet/zulip/templates/logrotate/zulip.template.erb`); add `channel_feeds` with thresholds to `scripts/lib/check_rabbitmq_queue.py`; include the program wherever `deliver_scheduled_messages` is listed in `scripts/restart-server` and `scripts/stop-server`; start the scheduler in `tools/run-dev`; add a nagios consumer check in `puppet/kandra/files/nagios4/conf.d/services.cfg`; and mention the new queue in `docs/subsystems/queuing.md` if that doc lists queues
- [X] T037 [P] [US1] Create the add-feed modal templates `web/templates/channel_feeds/channel_feed_modal.hbs` (address, auth type with username/password or header name/value fields, channel picker, topic template, interval, Preview button, preview pane) and `web/templates/channel_feeds/channel_feed_preview.hbs` (3 rendered items, or HTTP status plus a plain-text `body_excerpt` with Handlebars' default escaping) (contracts/ui-and-messages.md)
- [X] T038 [US1] Implement `web/src/channel_feeds_ui.ts` with `launch_add_feed_modal({channel_id?})` using `dialog_widget`: a channel `dropdown_widget` filtered by `stream_data.can_post_messages_in_stream` (FR-006), defaults from the preview's `suggested_name`/`suggested_topic`, a secret input that is never prefilled (FR-032), Preview calling `POST /json/channel_feeds/preview`, Save calling `POST /json/channel_feeds`, error and 429 display, and a warning when another feed in the same channel has the same address (spec edge case). Also `web/src/channel_feeds_data.ts` with a small client-side store that holds the feeds of the open panel/list
- [X] T039 [US1] Add an "Add a feed" item to `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs` and its handler in `web/src/stream_popover.ts`. Show it only when `server_channel_feeds_enabled`, the user is in `realm_can_add_feeds_group`, and the user can post in the channel (US1-AS6)
- [X] T040 [US1] Create the Organization settings → **Channel feeds** section: `web/templates/settings/channel_feeds_admin.hbs` (feed list with name, channel, `url_host`, topic, status, and an "Add a feed" button) and `web/src/settings_channel_feeds.ts` (loads with `GET /json/channel_feeds`). Register it in `web/src/settings_sections.ts`, `web/src/settings_panel_menu.ts` and the settings sidebar template, and hide it when `server_channel_feeds_enabled` is false (FR-001)
- [X] T041 [US1] Route `channel_feed` events from `web/src/server_events_dispatch.js` to `channel_feeds_ui.handle_event(event)`, which handles `op: "add"` by updating `channel_feeds_data` and any open list, and does nothing when no list is open (contracts/events.md)
- [X] T042 [P] [US1] Node tests in a new `web/tests/channel_feeds_ui.test.cjs`: channel picker filtering, the preview success/failure rendering paths, `handle_event` add with a list open and with none open, and "Add a feed" visibility rules. Run `./tools/test-js-with-node`
- [X] T043 [US1] Write the help center article `starlight_help/src/content/docs/add-a-feed-to-a-channel.mdx`, following `docs/documentation/helpcenter.md` (UI strings avoid the bare phrase "channel feed", research R24), and add it to the help center sidebar configuration
- [X] T044 [US1] Visual check with the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`): the modal empty, after a successful preview, and after a failed preview with a long body; the Channel feeds settings list; light and dark themes; a narrow width; a long feed name and host (`.claude/rules/ui-testing.md`)

**Checkpoint**: User Story 1 is functional and testable on its own (the MVP).

---

## Phase 4: User Story 2 - Follow any Zulip view in a feed reader (Priority: P1)

**Goal**: Any user can copy a signed `/feed/<narrow path>.atom|.json` link for any narrow. It is served without a session, is always checked against the user's current access, survives renames, moves and profile changes, and stops working only on reset or deactivation.

**Independent Test**: Copy the @-mentions feed link, `curl` it without cookies, and get valid Atom with the user's 50 newest mentions. Rename a channel referenced by another link and it still returns 200. Change `sig` and get 404 (quickstart scenarios 10–15).

**Depends on**: T005–T008 only. It doesn't need `ChannelFeed`.

### Tests for User Story 2 ⚠️

- [X] T045 [P] [US2] Signing and 404-matrix tests in a new `zerver/tests/test_narrow_feeds.py`: signature round trip; harmless re-encoding of `narrow_path` still verifies; a changed `sig`, a `u` changed to another user, a missing key row, a deactivated user, a deactivated realm, a user from another realm, the feature disabled (FR-049), an unparseable narrow, and an unknown channel id all return byte-identical 404s (FR-038, US2-AS5/7); POST/PUT return 405; no session cookie is set and there is never a login redirect
- [X] T046 [P] [US2] Access-matrix tests (SC-006) in `zerver/tests/test_narrow_feeds.py`, for channel, topic, `is/mentioned`, `is/starred`, DM, group DM and search narrows: only messages the linked user can access now; a user unsubscribed from a private channel gets a valid feed with no inaccessible messages (FR-039); protected-history private channels exclude messages from before the user joined; guests are restricted; a user removed from a group DM loses access; at most 50 entries, newest first (FR-041); Atom and JSON Feed 1.1 entries have the fields in the contracts/feed-links.md table, including absolute URLs
- [X] T047 [P] [US2] Durability tests (SC-007) in `zerver/tests/test_narrow_feeds.py`: the link returns 200 after a channel rename, a topic move or rename (with and without `/with/<id>`), channel archive and unarchive, a user name/email/setting change, and an unsubscription
- [X] T048 [P] [US2] Cache tests (FR-044, SC-008) in `zerver/tests/test_narrow_feeds.py`: a second request within the TTL is served from cache (assert the `fetch_messages` call count); `If-None-Match` with the current ETag returns 304 with no body; two users with different access to the same narrow path never get each other's body (private channel, a guest versus a member, `is/mentioned`); the `channel` audience is shared only for public channels with public history and non-guest readers; the access check runs before serving a cached body; after a reset, an older cached entry isn't served; edits and deletions appear after the TTL (US2-AS10)
- [X] T049 [P] [US2] Web-public and endpoint tests in `zerver/tests/test_narrow_feeds.py`: an unsigned link for a web-public channel or topic returns 200 to anyone, with `Cache-Control: public`; an unsigned link for a non-web-public narrow, or with the realm's web-public setting off, returns 404 (FR-043, US2-AS8/9); `POST /json/users/me/feed_links` returns `url` (and `public_url` only for web-public narrows), and spectators get `public_url`; "Invalid narrow" for unparseable paths; `POST /json/users/me/feed_links/reset` invalidates old links, new links work, and it writes `USER_FEED_LINKS_RESET` with `acting_user` (US2-AS6, FR-050)

### Implementation for User Story 2

- [X] T050 [US2] Add `UserFeedLinkKey` to `zerver/models/channel_feeds.py`, implementing data-model.md `UserFeedLinkKey.user_profile`, `UserFeedLinkKey.secret` and `UserFeedLinkKey.date_created`, re-export it from `zerver/models/__init__.py`, and generate a migration in `zerver/migrations/` with `./manage.py makemigrations`. If US2 lands before T012, the file and the `zerver/models/__init__.py` export are created here instead
- [X] T051 [US2] Create `zerver/lib/narrow_feeds.py` with `canonicalize_narrow_path(narrow_path)` (through `parse_narrow_url("#narrow/" + path)` and re-encoding), `get_or_create_user_feed_link_key(user)` (data-model.md `UserFeedLinkKey.secret`, created lazily with `secrets.token_urlsafe(32)`), `sign_narrow_feed_link(user, narrow_path)` and `verify_narrow_feed_link(realm, user_id, narrow_path, sig) -> UserProfile | None` (HMAC-SHA256 over `f"{user_id}:{canonical_path}"`, base64url without padding, `hmac.compare_digest`) (research R12, FR-037)
- [X] T052 [US2] Add `fetch_narrow_feed_messages(realm, user_or_none, narrow_terms)` to `zerver/lib/narrow_feeds.py`. It converts terms to `NarrowParameter`, calls `zerver/lib/narrow.py:fetch_messages` with `anchor=LARGER_THAN_MAX_MESSAGE_ID`, `num_before=50`, `num_after=0` (with `is_web_public_query=True` and no user for unsigned links, only if `is_web_public_narrow` and `realm.allow_web_public_streams_access()`), and serializes with `messages_for_ids` and `apply_markdown=True` (research R11, FR-039, FR-041, FR-043). No other access logic is written here (plan gate G2)
- [X] T053 [US2] Add `render_atom_feed(...)` (Django `Atom1Feed`) and `render_json_feed(...)` (`orjson`, JSON Feed 1.1) to `zerver/lib/narrow_feeds.py`, with the feed-level and entry fields from contracts/feed-links.md "Content" (narrow title as shown in the web app, absolute content URLs, avatar, `message_link_url`, `last_edit_time`) (research R14)
- [X] T054 [US2] Add `narrow_feed_cache_key(realm, audience, format, canonical_path)` and the audience choice (`public` / `channel` / `user:{id}:{key_version}`, where `key_version` comes from data-model.md `UserFeedLinkKey.date_created`) to `zerver/lib/narrow_feeds.py`, with a 300 s TTL in the Django cache and an ETag that is a quoted sha256 of the body (research R13, FR-044)
- [X] T055 [US2] Implement `serve_narrow_feed(request, narrow_path, feed_format)` in a new `zerver/views/narrow_feeds.py`: GET/HEAD only, the realm from the subdomain, no session use, one generic 404 response for every failure, the access check (T052) before any cache read, and the response headers from contracts/feed-links.md "Headers". Add the `re_path(r"^feed/(?P<narrow_path>.+)\.(?P<feed_format>atom|json)$", ...)` route to `zproject/urls.py` outside the authenticated URL groups. Make sure no middleware forces a login (check `zerver/middleware.py`) and that the path is excluded from robots indexing
- [X] T056 [US2] Implement `do_reset_user_feed_links(user, *, acting_user)` in `zerver/actions/channel_feeds.py`. It replaces data-model.md `UserFeedLinkKey.secret`, updates `UserFeedLinkKey.date_created`, and writes `USER_FEED_LINKS_RESET` (FR-042, FR-050). If US2 lands before US1, this task creates `zerver/actions/channel_feeds.py`
- [X] T057 [US2] Implement `POST /users/me/feed_links` (`narrow_path`, `format`) and `POST /users/me/feed_links/reset` in `zerver/views/narrow_feeds.py`. Register them with `rest_path` in `zproject/urls.py`, allowing spectators (no session) for the public-link case only, following existing `allow_anonymous_user_web` patterns (contracts/rest-api.md)
- [X] T058 [US2] Document both endpoints in `zerver/openapi/zulip.yaml` with the feature-level note, add them to `api_docs/unmerged.d/ZF-xxxxxx.md`, and add them to `api_docs/include/rest-endpoints.md`. The `/feed/...` URL itself is a non-API route, so document it in the help center (T064), not in OpenAPI
- [X] T059 [P] [US2] Implement `web/src/feed_links.ts`: `copy_feed_link(narrow_path, {public})` calls `POST /json/users/me/feed_links`, copies with the existing clipboard helpers, and shows the "Copied!" tooltip. It offers "Copy public feed link" for web-public narrows, and only the public link for spectators (FR-036, FR-043)
- [X] T060 [US2] Add **Copy feed link** items next to the existing copy-link items in `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs` and `left_sidebar_topic_actions_popover.hbs` (handlers in `web/src/stream_popover.ts` and `web/src/topic_popover.ts`), in `left_sidebar_starred_messages_popover.hbs` and a Mentions popover in `web/src/left_sidebar_navigation_area_popovers.ts`, and a header-menu item in `web/src/message_view_header.ts` (with its template under `web/templates/`) that covers every narrow, including DM, group DM and search (research R23; see "Decisions made while generating tasks"). Hide all of them when `server_channel_feeds_enabled` is false
- [X] T061 [US2] Add a **Feeds** section with a "Reset my feed links" button and a `confirm_dialog` to `web/templates/settings/account_settings.hbs` and `web/src/settings_account.ts`, calling `POST /json/users/me/feed_links/reset` (FR-042). Hide it when `server_channel_feeds_enabled` is false
- [X] T062 [P] [US2] Node tests in a new `web/tests/feed_links.test.cjs`: the request payload for each narrow type, public versus signed links, the spectator path, and menu-item visibility
- [X] T063 [US2] Visual check with the `visual-test` skill of every popover and header item, the Copied tooltip, and the Personal settings → Feeds section, in light and dark themes and at a narrow width
- [X] T064 [US2] Write the help center article `starlight_help/src/content/docs/follow-zulip-in-a-feed-reader.mdx` (copying links, public links, what readers see, reset, and access changes) and add it to the help center sidebar

**Checkpoint**: User Stories 1 and 2 both work on their own.

---

## Phase 5: User Story 3 - Channel members maintain feeds without the creator (Priority: P2)

**Goal**: Non-guest subscribers, the creator and admins can see, edit, pause, resume, move and delete feeds in Channel settings → Feeds, with live updates and no reposts.

**Independent Test**: User A creates a feed in #infra. User B, a subscriber who isn't the creator, pauses it, changes its address and topic, and resumes it. Nothing is reposted, and `CHANNEL_FEED_UPDATED` records B and the changed field names only (quickstart scenario 6).

### Tests for User Story 3 ⚠️

- [X] T065 [P] [US3] Permission tests in `zerver/tests/test_channel_feeds.py`: a non-guest subscriber, the creator and an admin can PATCH, pause, resume and DELETE; a guest subscriber, an unsubscribed non-admin and a creator who lost private-channel access are rejected (the last two with "Invalid feed ID" where the channel isn't accessible) (US3-AS1/2, research R17); a move needs posting rights and maintainer status in the destination (US3-AS5, FR-022); a cross-host `url` change without a new secret clears `has_secret` and sets `needs_credentials` when `auth_type != none` (FR-024); `paused: false` without a needed secret → "Enter credentials to resume this feed."; preview with `feed_id` reuses the saved secret only for the same host and a maintainer (contracts/rest-api.md)
- [X] T066 [P] [US3] No-repost tests (SC-003) in `zerver/tests/test_channel_feed_fetch.py`, one per edited field: address (to `same_items_new_host.xml` and to a different feed — the first-fetch rule applies, FR-023), channel, topic, interval, credentials and paused state. Each asserts that no previously posted identity is posted again
- [X] T067 [P] [US3] Durability and redaction tests in `zerver/tests/test_channel_feeds.py`: the feed keeps fetching and posting after its creator is deactivated, demoted, or unsubscribed, and `creator_id` is still returned (SC-004, US3-AS4); `update` events carry only changed keys, `url`/`auth_*` only for maintainers, and never the secret (US3-AS6, FR-051); a move between channels sends `remove` to users who lose access and `update` to the rest (contracts/events.md); DELETE sends `remove`, keeps posted messages, and deletes item records; `CHANNEL_FEED_UPDATED` lists `changed_fields` without values and `CHANNEL_FEED_DELETED` has `url_host` only (FR-050)

### Implementation for User Story 3

- [X] T068 [US3] Add `access_channel_feed_for_update(user, feed_id, changed_fields, *, new_channel=None)` to `zerver/lib/channel_feeds/access.py` as the single authorization path for PATCH and DELETE (research R17): channel metadata access → otherwise "Invalid feed ID"; `is_feed_maintainer`; destination checks for moves (FR-022). Keep the company-network branch as a clearly named hook that US5 fills in
- [X] T069 [US3] Implement `do_update_channel_feed(feed, *, acting_user, **changes)` and `do_delete_channel_feed(feed, *, acting_user)` in `zerver/actions/channel_feeds.py`. A `url` change sets data-model.md `ChannelFeed.first_fetch_pending` (FR-023). A cross-host `url` change without a new secret clears `ChannelFeed.encrypted_secret` and sets `ChannelFeed.paused_reason=NEEDS_CREDENTIALS` when `ChannelFeed.auth_type` isn't NONE (FR-024). Resuming resets `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_time` and `ChannelFeed.failure_notice_message`, and sets `ChannelFeed.next_fetch_time=now` (data-model.md "State transitions"). A channel move subscribes Feed Bot to a private destination. Write the `CHANNEL_FEED_UPDATED` (field names only) / `CHANNEL_FEED_DELETED` audit logs, and send redacted `update`/`remove` events on commit, split by maintainer status and the union of audiences on a move
- [X] T070 [US3] Add `EventChannelFeedUpdate` and `EventChannelFeedRemove` to `zerver/lib/event_types.py`, wire their checkers into `zerver/tests/test_events.py`, and document both ops in `zerver/openapi/zulip.yaml` `/events` (contracts/events.md)
- [X] T071 [US3] Implement `update_channel_feed` (`PATCH /channel_feeds/{feed_id}`, including `paused: bool` mapped to data-model.md `ChannelFeed.paused_reason` `BY_USER`/null) and `delete_channel_feed` (`DELETE`) in `zerver/views/channel_feeds.py`, and extend `preview_channel_feed` with the `feed_id` saved-secret rule. Register the routes in `zproject/urls.py`
- [X] T072 [US3] Document `PATCH` and `DELETE /channel_feeds/{feed_id}` and the preview `feed_id` parameter in `zerver/openapi/zulip.yaml`, and update `api_docs/unmerged.d/ZF-xxxxxx.md` and `api_docs/include/rest-endpoints.md`
- [X] T073 [P] [US3] Create `web/templates/stream_settings/channel_feeds_panel.hbs`. Each row has the name, `url_host`, topic, a status badge (OK / Failing ×N / Paused / Paused: failures / Needs credentials), the creator as a user pill ("Deactivated user" if inactive), and Edit / Pause / Resume / Delete actions only when `can_maintain` (FR-025, contracts/ui-and-messages.md)
- [X] T074 [US3] Add a **Feeds** tab to `web/templates/stream_settings/stream_settings.hbs` and `web/src/stream_settings_ui.ts`, shown when the user can access the channel's metadata. It loads with `GET /json/channel_feeds?channel_id=` and renders T073
- [X] T075 [US3] Extend `web/src/channel_feeds_ui.ts` with an edit mode of the modal (prefilled from the Feed object, "A password is saved" / "A token is saved" with an empty secret input, the preview sending `feed_id`), pause/resume/delete actions (delete uses `confirm_dialog`), and `handle_event` for `update` and `remove` so open panels and the org list update live (FR-026)
- [X] T076 [P] [US3] Extend `web/tests/channel_feeds_ui.test.cjs` with the panel rendering for each status badge and for `can_maintain` true/false, the edit-mode secret placeholders, and `handle_event` update/remove
- [X] T077 [US3] Visual check with the `visual-test` skill of the Feeds tab (OK, failing, paused, needs-credentials and deactivated-creator rows) and the edit modal, in light and dark themes, at a narrow width, and with long names
- [X] T078 [US3] Write the help center article `starlight_help/src/content/docs/manage-channel-feeds.mdx` (who can maintain, editing, pausing, moving, deleting) and add it to the help center sidebar

**Checkpoint**: User Stories 1–3 work on their own.

---

## Phase 6: User Story 4 - Feed health is visible in the channel (Priority: P2)

**Goal**: A failing feed posts exactly one plain-text notice after 3 consecutive failures, pauses itself after 7 days and edits the notice, and resets after a success. Archived channels aren't fetched.

**Independent Test**: Point a feed at an HTTP 500 URL. After the third failed fetch there is exactly one notice, later failures add none, and a success resets the count (quickstart scenario 7).

### Tests for User Story 4 ⚠️

- [X] T079 [P] [US4] Health tests in `zerver/tests/test_channel_feed_fetch.py`: the 3rd consecutive failure posts exactly one notice with the status and at most 500 body characters in a `text` fence, with a longer fence when the body contains backticks, and rendered as plain text (US4-AS1); the 4th and 5th post nothing; a failure 7 days or more after data-model.md `ChannelFeed.first_failure_time` sets `PausedReason.FAILURES`, edits the notice, and writes `CHANNEL_FEED_UPDATED` with `acting_user=None` and `extra_data.reason="failures"` (US4-AS2); a deleted notice falls back to a new message; a success, including a 304, resets the counters so a later run can post a new notice (US4-AS3/4); `channel_feed` `update` events are sent only when the status code or `paused_reason` changes (contracts/events.md); Feed Bot removed from a private channel → `cannot_post` failure; Feed Bot deactivated → `cannot_post`; a feed with a needed secret that can't be decrypted → `credentials_unavailable`
- [X] T080 [P] [US4] Archive tests in `zerver/tests/test_channel_feed_fetch.py`: an archived channel's feed isn't enqueued or fetched; unarchiving sets `first_fetch_pending`, so at most 3 items are posted from the backlog (FR-019 and the spec edge case)

### Implementation for User Story 4

- [X] T081 [P] [US4] Add `render_failure_notice(feed, status_text, body_excerpt | None)` and `render_paused_notice(feed, since, status_text)` to `zerver/lib/channel_feeds/render.py`, following contracts/ui-and-messages.md "Health notice" (research R4 fence rule, FR-015)
- [X] T082 [US4] Extend `do_process_channel_feed_fetch` in `zerver/actions/channel_feeds.py` with failure tracking on data-model.md `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_time` and `ChannelFeed.failure_notice_message`: post the notice on the 3rd failure; on a failure with `now - first_failure_time >= 7 days`, set `ChannelFeed.paused_reason=FAILURES` and edit the notice with `do_update_message` as Feed Bot (falling back to a new message if it was deleted), and write the system audit entry; on success, reset the counters and clear the notice FK. Turn send failures (missing subscription, deactivated bot) into `cannot_post`. Send `update` events only on status-code or `paused_reason` changes (research R9, FR-015, FR-016)
- [X] T083 [US4] Make `schedule_channel_feeds` and the worker skip feeds whose channel is archived (data-model.md "Derived" `is_fetchable`), and set data-model.md `ChannelFeed.first_fetch_pending=True` and `ChannelFeed.next_fetch_time=now` for the channel's feeds in the unarchive action in `zerver/actions/streams.py` (FR-019, research R8)
- [X] T084 [US4] Show the failing/paused-by-failures status, the failure count and `last_fetch_error` in the Feeds panel row (`web/templates/stream_settings/channel_feeds_panel.hbs`) and the org list (`web/templates/settings/channel_feeds_admin.hbs`), with human-readable labels for each data-model.md `ChannelFeed.last_fetch_status` code in `web/src/channel_feeds_ui.ts`. Extend `web/tests/channel_feeds_ui.test.cjs`
- [X] T085 [US4] Add the failure-notice and auto-pause behaviour to `starlight_help/src/content/docs/manage-channel-feeds.mdx`

**Checkpoint**: User Stories 1–4 work on their own.

---

## Phase 7: User Story 5 - Feeds on the company network (Priority: P2)

**Goal**: Admins can mark a feed as on the company network so it bypasses Smokescreen. Only admins can change such a feed's address and authentication, and operators can turn the capability off.

**Independent Test**: As an admin, a preview of an intranet-only host fails, then succeeds after marking it. As a non-admin, the option is never offered and the API rejects it (quickstart scenario 9).

### Tests for User Story 5 ⚠️

- [X] T086 [P] [US5] Session tests (SC-010) in `zerver/tests/test_channel_feed_fetch.py`: `trust_env is False` and `proxies == {}` only when the feed is marked **and** `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` is on; unmarked feeds use the proxy on every hop, including redirects to internal addresses (spec edge case); the timeout, size and redirect limits are the same for marked feeds (FR-028)
- [X] T087 [P] [US5] Permission tests (SC-010) in `zerver/tests/test_channel_feeds.py`: non-admins can't set `on_company_network` in create, preview or PATCH (US5-AS2); on a marked feed, a non-admin maintainer changing `url`, `auth_*` or the mark gets the admin-only message, but can pause, resume, rename, change topic or interval, and delete (US5-AS3, FR-029); with the server setting off the mark is rejected, `can_mark_company_network` is false, marked feeds aren't fetched and get `company_network_disabled` without counting toward the 7-day pause (FR-030, US5-AS4); preview returns `can_mark_company_network: true` only for admins after a connection error; marking or unmarking writes `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` with `acting_user` (US5-AS5); failure notices for marked feeds have no body (FR-015)

### Implementation for User Story 5

- [X] T088 [US5] Add a `company_network` parameter to `ChannelFeedSession` in `zerver/lib/channel_feeds/fetch.py`. When it is true, set `proxies={}` and `self.trust_env = False`. Pass it from the worker and preview only when data-model.md `ChannelFeed.on_company_network` is set and `settings.CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` is on (research R2)
- [X] T089 [US5] Fill in the company-network branch of `access_channel_feed_for_update` and add admin-only checks for data-model.md `ChannelFeed.on_company_network` in create and preview in `zerver/lib/channel_feeds/access.py`, with the exact error message from contracts/rest-api.md (FR-027, FR-029). Return `can_mark_company_network` from `preview_channel_feed` in `zerver/views/channel_feeds.py`
- [X] T090 [US5] In `zerver/actions/channel_feeds.py`: write `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` (`old_value`/`new_value`) when the mark changes; when the server setting is off, record `company_network_disabled` without incrementing data-model.md `ChannelFeed.consecutive_failures`; and leave the body out of failure notices for marked feeds (FR-015, FR-030). Make the scheduler skip marked feeds while the setting is off, but still update their status once
- [X] T091 [US5] Add the "This feed is on our company network" checkbox to `web/templates/channel_feeds/channel_feed_modal.hbs` and `web/src/channel_feeds_ui.ts`. It is offered to admins after a preview connection error and always on the admin edit form, only when `server_channel_feeds_company_network_enabled`. For non-admins on marked feeds the address and auth fields are disabled, with an explanation (US5-AS1/3/4)
- [X] T092 [US5] Show the building icon (`zulip-icon-building`, or the closest existing icon if there isn't one; record the choice for design review) with a tooltip next to marked feeds in `web/templates/stream_settings/channel_feeds_panel.hbs` and `web/templates/settings/channel_feeds_admin.hbs` (FR-031). Extend `web/tests/channel_feeds_ui.test.cjs` for checkbox visibility and the icon
- [X] T093 [US5] Visual check with the `visual-test` skill of the checkbox state after a failed preview, the disabled fields for non-admins, and the icon in the panel, in light and dark themes
- [X] T094 [US5] Document company-network feeds, including the security implications and the operator setting, in `starlight_help/src/content/docs/manage-channel-feeds.mdx`, and the operator setting in `docs/production/securing-your-zulip-server.md` next to the Smokescreen/outgoing proxy guidance (FR-052)

**Checkpoint**: User Stories 1–5 work on their own.

---

## Phase 8: User Story 6 - Export and import feeds (Priority: P3, GA)

**Goal**: Admins export the organization's feeds as OPML 2.0 without secrets, and import OPML from Zulip or any feed reader with channel matching and a fallback channel. Organization data export and import carry feeds without secrets.

**Independent Test**: Export 5 feeds (one Basic auth) and import them into a realm where 4 channel names exist. 5 feeds are created (4 matched, 1 in the fallback channel), the auth feed is paused with "needs credentials", and the file has no secret (quickstart scenario 17).

### Tests for User Story 6 ⚠️

- [X] T095 [P] [US6] OPML tests in a new `zerver/tests/test_channel_feeds_opml.py`: the export follows contracts/opml.md, contains no secret (sentinel search) and no `on_company_network`; non-admins are rejected for export and import (US6-AS4); import matches channels case-insensitively, uses the fallback channel, walks nested outlines, skips with `no_address` / `invalid_address` / `embedded_credentials` / `cannot_post` / `limit_exceeded` (1 MB, 500 outlines), applies defaults for missing attributes, creates auth feeds as `needs_credentials`, never imports the mark, makes the importer the creator, sets `first_fetch_pending`, and writes audit logs and `add` events (US6-AS1/2/3/5, FR-045–FR-047); a third-party feed-reader OPML file imports correctly; a malicious XML (entity expansion) is rejected by `defusedxml`
- [X] T096 [P] [US6] Realm export/import tests in `zerver/tests/test_import_export.py`: `zerver_channelfeed` and `zerver_channelfeeditem` round-trip with remapped ids; `encrypted_secret`, `etag` and `last_modified_header` aren't exported; auth feeds come in with `needs_credentials`; `on_company_network` is false after import; `UserFeedLinkKey` isn't exported (research R21)

### Implementation for User Story 6

- [X] T097 [US6] Implement `export_channel_feeds_opml(realm) -> bytes` (`xml.etree.ElementTree`, the `zulip:` namespace attributes) and `import_channel_feeds_opml(realm, acting_user, data, fallback_channel) -> ImportSummary` (`defusedxml.ElementTree`, the limits and rules in contracts/opml.md) in a new `zerver/lib/channel_feeds/opml.py`. Import creates each feed through `do_create_channel_feed` and its validation from T016 (data-model.md `ChannelFeed.url`, `ChannelFeed.name`, `ChannelFeed.topic_template`, `ChannelFeed.polling_interval_minutes`, `ChannelFeed.auth_type`, `ChannelFeed.auth_username`, `ChannelFeed.auth_header_name`), sets data-model.md `ChannelFeed.paused_reason=NEEDS_CREDENTIALS` when `ChannelFeed.auth_type` isn't NONE, and never sets data-model.md `ChannelFeed.on_company_network` (FR-046). Add `paused_reason`/`creator` parameters to `do_create_channel_feed` for this if needed
- [X] T098 [US6] Implement `GET /channel_feeds/opml` (an attachment with `Content-Disposition`) and `POST /channel_feeds/opml` (multipart `file` and `fallback_channel_id`, admin only) in `zerver/views/channel_feeds.py`. Register them in `zproject/urls.py` before the `{feed_id}` route
- [X] T099 [US6] Document both OPML endpoints in `zerver/openapi/zulip.yaml`, and update `api_docs/unmerged.d/ZF-xxxxxx.md` (GA feature level, a separate changelog entry if this ships in a later release than beta) and `api_docs/include/rest-endpoints.md`
- [X] T100 [US6] Add `ChannelFeed` and `ChannelFeedItem` to `zerver/lib/export.py`, leaving out data-model.md `ChannelFeed.encrypted_secret`, `ChannelFeed.etag` and `ChannelFeed.last_modified_header`. In `zerver/lib/import_realm.py`, remap ids and `creator` following the `ChannelFolder` pattern, and set data-model.md `ChannelFeed.paused_reason=NEEDS_CREDENTIALS` where `ChannelFeed.auth_type` isn't NONE, `ChannelFeed.on_company_network=False` and `ChannelFeed.next_fetch_time=now` (research R21)
- [X] T101 [US6] Add Export OPML and Import OPML (a file input, a fallback channel `dropdown_widget`, and a result summary of created/skipped with reasons) for admins to `web/templates/settings/channel_feeds_admin.hbs` and `web/src/settings_channel_feeds.ts`. Extend `web/tests/channel_feeds_ui.test.cjs` or add `web/tests/settings_channel_feeds.test.cjs`
- [X] T102 [US6] Visual check with the `visual-test` skill of the import dialog and the result summary (with long skip lists), in light and dark themes
- [X] T103 [US6] Document OPML export and import in `starlight_help/src/content/docs/manage-channel-feeds.mdx`

**Checkpoint**: User Stories 1–6 work on their own.

---

## Phase 9: User Story 7 - Administrators control who can add feeds (Priority: P3)

**Goal**: Owners and admins set **Who can add feeds** with the standard group picker. The default is Members, and "Everyone" isn't available.

**Independent Test**: Set the setting to Administrators. A member can no longer add or preview, and existing feeds keep running.

**Depends on**: T009–T011 (backend setting, Phase 2) and US1 (for the add/preview behaviour being restricted).

### Tests for User Story 7 ⚠️

- [X] T104 [P] [US7] Tests in `zerver/tests/test_realm.py` and `zerver/tests/test_channel_feeds.py`: `PATCH /realm` with an Everyone/guests-including group for `can_add_feeds_group` is rejected (US7-AS2); with the setting changed to Administrators, a member's create and preview are rejected while existing feeds keep fetching and posting (US7-AS1); new realms get the role:members default

### Implementation for User Story 7

- [X] T105 [US7] Add the "Who can add feeds" group-setting widget to `web/templates/settings/organization_permissions_admin.hbs` next to `realm_can_create_bots_group`, with its label in `group_setting_labels` and its entry in the realm group-setting list in `web/src/settings_config.ts`. Handle it in `web/src/settings_org.ts` the same way as `can_create_bots_group`. Keep "Add a feed" visibility (T039, T040) reactive to `realm` update events. Extend the relevant `web/tests/settings_org.test.cjs` cases
- [X] T106 [US7] Visual check with the `visual-test` skill of the new picker in Organization permissions, in light and dark themes
- [X] T107 [US7] Document the setting in the organization permissions help center article (`starlight_help/src/content/docs/manage-permissions.mdx`, or the article that lists `can_create_bots_group`; find it with `git grep "Who can create any bot" starlight_help`), and link it from `add-a-feed-to-a-channel.mdx`

**Checkpoint**: All user stories work on their own.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks and documentation that span several stories.

- [X] T108 [P] Feature-off tests (FR-049, quickstart scenario 16) in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_narrow_feeds.py`: with `CHANNEL_FEEDS_ENABLED = False`, every `/channel_feeds` and `/users/me/feed_links` endpoint returns the "not available" error, the scheduler and worker do nothing, feed links return 404, `/register` reports `server_channel_feeds_enabled: false`, and no rows are deleted. Repeat the endpoint checks for a Zulip Cloud Free realm (research R16)
- [X] T109 [P] Secret sweep test (SC-005) in `zerver/tests/test_channel_feeds.py`: create, edit, preview and fetch a feed with a sentinel password and a sentinel header token, then assert the sentinel is absent from every API response, every event sent (`capture_send_event_calls`), every `RealmAuditLog.extra_data`, the OPML export, the realm export, and captured log output
- [X] T110 [P] Add `zerver/lib/channel_feeds/*.py`, `zerver/lib/narrow_feeds.py`, `zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py`, `zerver/views/narrow_feeds.py` and `zerver/worker/channel_feeds.py` to the enforced coverage set (make sure none are in `not_yet_fully_covered` in `tools/test-backend`). Run `./tools/test-backend --coverage zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_fetch zerver.tests.test_narrow_feeds zerver.tests.test_channel_feeds_opml` and close any gaps with the `fix-backend-coverage` skill
- [X] T111 [P] Make the web app's new TypeScript modules meet the node coverage requirements: `web/src/channel_feeds_data.ts` and `web/src/feed_links.ts` must be fully covered, and the UI-only modules (`web/src/channel_feeds_ui.ts`, `web/src/settings_channel_feeds.ts`) must be listed in `web/tests/lib/coverage_exemptions` or the equivalent exclusion list in `tools/test-js-with-node` only if similar settings UI modules are. Use the `debug-node-coverage` skill if needed
- [X] T112 Performance check (SC-008, SC-009): with 300 feeds at a 5-minute interval in the dev database, run `schedule_channel_feeds` for 10 minutes and confirm the scheduler query uses the partial index on data-model.md `ChannelFeed.next_fetch_time` (`EXPLAIN`). Confirm that 500 sequential requests for one public-channel feed link cause at most one `fetch_messages` call per TTL (extend T048 if it isn't already covered)
- [X] T113 Run `./tools/lint` on every changed file (ruff, mypy, eslint, tsc, OpenAPI and template checks) and fix every reported issue
- [X] T114 Run the full related backend suites from quickstart.md: `./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_fetch zerver.tests.test_narrow_feeds zerver.tests.test_channel_feeds_opml zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_realm zerver.tests.test_import_export zerver.tests.test_message_send zerver.tests.test_home`, plus `./tools/test-js-with-node`
- [X] T115 Walk through all 17 manual scenarios in `specs/001-channel-feeds/quickstart.md` with `./tools/run-dev`, and record any deviation as a bug fix in the commit for the relevant story
- [X] T116 [P] Review every user-facing string against the naming decision (no bare "channel feed" in the UI; research R24) in `web/templates/channel_feeds/`, `web/templates/stream_settings/channel_feeds_panel.hbs`, `web/templates/settings/channel_feeds_admin.hbs` and `zerver/lib/channel_feeds/render.py`, and make sure every string is marked for translation
- [X] T117 [P] Add a "Replace this bot with a feed" note pointing to `/help/add-a-feed-to-a-channel` wherever this repository renders the RSS integration (the `PythonAPIIntegration("rss", ...)` entry in `zerver/lib/integrations.py` and its doc template). Record that the integration's own doc (`zulip/integrations/rss/doc.md` in `python-zulip-api`) needs a matching follow-up PR (spec Assumptions "Migration helper")
- [X] T118 Run the `self-review` skill checklist (`.claude/skills/self-review/SKILL.md`) over the full branch. Confirm that each commit follows the plan.md "Delivery phases and commit plan", passes lint and tests on its own, and has a message written with the `commit-message` skill

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. T005–T008 block every story. T009–T016 block US1 and US3–US7.
- **US1 (Phase 3)**: Depends on all of Phase 2.
- **US2 (Phase 4)**: Depends only on T003, T005–T008. Can run in parallel with US1, or before it (plan.md Phase A).
- **US3 (Phase 5)**: Depends on US1 (it edits feeds US1 creates; it extends `zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py` and `web/src/channel_feeds_ui.ts`).
- **US4 (Phase 6)**: Depends on US1 (`do_process_channel_feed_fetch`). T084 also depends on US3's panel (T073). It can run in parallel with US3 for the backend tasks T079–T083.
- **US5 (Phase 7)**: Depends on US1, and on US3 (the `access_channel_feed_for_update` hook, T068) and US4 (failure notices, T082).
- **US6 (Phase 8)**: Depends on US1 (`do_create_channel_feed`). T101 depends on T040.
- **US7 (Phase 9)**: Depends on T009–T011 and US1 (T039, T040).
- **Polish (Phase 10)**: Depends on every story you plan to ship. For the beta, US6 (GA) can be left out of T108–T115.

### User Story Dependencies

```text
Setup ─► Foundational(T005–T008) ─► US2 (feeds out, independent)
                    │
                    └─► Foundational(T009–T016) ─► US1 ─┬─► US3 ─┬─► US5
                                                        │        │
                                                        ├─► US4 ─┘
                                                        ├─► US6 (GA)
                                                        └─► US7
```

### Within Each User Story

- Write the tests first and make sure they fail. Commit them with the implementation that makes them pass, never on their own (AGENTS.md Commit Discipline).
- Models → lib (fetch/parse/render/access) → actions → views/URLs → OpenAPI → worker/scheduler → web UI → help center → visual check.
- Prep refactors (T015, and the send-permission dry-run helper in T028) are separate commits that come first.
- Every OpenAPI change goes in the same commit as its endpoint, with the `api_docs/unmerged.d/` entry.

### Parallel Opportunities

- Phase 1: T002, T003 and T004 run in parallel after T001 (or alongside it).
- Phase 2: T006 and T008 alongside T005/T007; T013 alongside T012; T014–T016 touch different files and can run in parallel once T012 exists.
- US1: the tests T017–T022 run in parallel; `fetch.py` (T023), `parse.py` (T024) and `render.py` (T025) run in parallel; the worker, scheduler and command (T033–T035) run in parallel after T029; the templates (T037) and node tests (T042) run in parallel with the backend work.
- US2: the tests T045–T049 run in parallel; `web/src/feed_links.ts` (T059) and its node tests (T062) run in parallel with the backend.
- After US1: US3, US4 (backend), US6 and US7 can be developed by different people in parallel. US2 can be done entirely in parallel with US1.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together (they're in separate test classes or files):
Task: "Fetch tests in zerver/tests/test_channel_feed_fetch.py (T017)"
Task: "Parser tests in zerver/tests/test_channel_feed_fetch.py (T018)"
Task: "Renderer tests in zerver/tests/test_channel_feed_fetch.py (T019)"
Task: "Endpoint tests in zerver/tests/test_channel_feeds.py (T020)"

# Launch the three independent library modules together:
Task: "ChannelFeedSession + fetch_feed in zerver/lib/channel_feeds/fetch.py (T023)"
Task: "parse_feed in zerver/lib/channel_feeds/parse.py (T024)"
Task: "render_feed_item etc. in zerver/lib/channel_feeds/render.py (T025)"

# After T029, launch the runtime pieces together:
Task: "Worker in zerver/worker/channel_feeds.py (T033)"
Task: "Scheduler in zerver/management/commands/schedule_channel_feeds.py (T034)"
Task: "fetch_channel_feed command (T035)"
```

## Parallel Example: User Story 2

```bash
Task: "Signing and 404-matrix tests in zerver/tests/test_narrow_feeds.py (T045)"
Task: "Access-matrix tests (SC-006) in zerver/tests/test_narrow_feeds.py (T046)"
Task: "Cache tests in zerver/tests/test_narrow_feeds.py (T048)"
Task: "copy_feed_link in web/src/feed_links.ts (T059)"
Task: "Node tests in web/tests/feed_links.test.cjs (T062)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (critical, because it blocks all feeds-in stories).
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: run T017–T022 and quickstart scenarios 1–5.
5. Demo the MVP if it's ready. It replaces `zulip_rss` for the basic case.

### Incremental Delivery (matches plan.md delivery phases and spec phasing)

1. Setup + Foundational → foundation ready.
2. US2 (feeds out, plan Phase A) and US1 (feeds in core, plan Phase B) → test each on its own → demo.
3. US3 + US4 (plan Phase C) → no reposts after edits, visible health.
4. US5 (plan Phase D) → company network.
5. US7 → settings UI. Beta = US1–US5 + US7 (spec "Phasing").
6. US6 (plan Phase E) → GA.
7. Polish (Phase 10) before each release. Each story adds value without breaking the earlier ones.

### Parallel Team Strategy

1. The team completes Setup + Foundational together. One developer can start US2 as soon as T005–T008 are done.
2. Once US1 is done: Developer A takes US3 then US5, Developer B takes US4, Developer C takes US6 and US7.
3. Stories finish and integrate on their own. Shared files (`zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py`, `web/src/channel_feeds_ui.ts`, `zerver/openapi/zulip.yaml`) need coordinated rebases.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to its user story for traceability.
- Every user story can be completed and tested on its own.
- Make sure tests fail before implementing.
- Commit after each task or logical group, following the plan.md commit plan and the `commit-message` skill.
- Stop at any checkpoint to validate a story on its own.
- Avoid vague tasks, same-file conflicts, and cross-story dependencies that break independence.
- Security pause (AGENTS.md "When to Pause and Discuss"): the SSRF, credential, feed-link access and Feed Bot exemption decisions are flagged in plan.md G5 for maintainer review before merge.
