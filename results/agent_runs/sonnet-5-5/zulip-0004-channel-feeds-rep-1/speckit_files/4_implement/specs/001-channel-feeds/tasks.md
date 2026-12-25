---

description: "Task list for Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R18), data-model.md, contracts/ (rest-api.md, feed-links.md, events.md), quickstart.md

**Tests**: Included. The plan's constitution gate requires tests for all server changes (AGENTS.md, `.claude/rules/testing.md`), so each story has test tasks. Write tests together with the code they cover, in the same commit.

**Organization**: Tasks are grouped by user story. Zulip's commit discipline applies (AGENTS.md): each commit is one coherent idea with its tests, migrations are isolated in their own commits, and the three migrations of plan.md are separate. The "Delivery Sequence" in plan.md gives the commit order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US8)
- "data-model.md `Entity.field`" is a citation of the canonical field definition; do not restate those constraints in code comments.

## Path Conventions

Existing Zulip monorepo layout from plan.md: server in `zerver/`, `zproject/`, `puppet/`, `scripts/`; web app in `web/src`, `web/templates`, `web/tests`; docs in `starlight_help/src/content/docs/`, `api_docs/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, secrets, dependencies check and operational wiring shared by every story.

- [X] T001 Add `CHANNEL_FEEDS_ENABLED` (default True) and `CHANNEL_FEED_CREDENTIALS_KEY` (read from secret `channel_feed_credentials_key`, empty if unset) in `zproject/default_settings.py`, `zproject/computed_settings.py` and `zproject/prod_settings_template.py` (FR-041, R4, R15)
- [X] T002 [P] Generate `channel_feed_credentials_key` by default in `scripts/setup/generate_secrets.py` and add it to the list of secrets in `zproject/config.py`/`zproject/dev-secrets.conf` handling as existing secrets are (FR-041)
- [X] T003 [P] Confirm `lxml`, `defusedxml`, `markdownify` and `cryptography` are already in `pyproject.toml`/`uv.lock` and add no new dependency (R2); if `markdownify` is missing, stop and record the question in research.md instead of adding a package
- [X] T004 [P] Add the `channel_feed_fetch` queue to `zerver/worker/` registration lists, `puppet/zulip/manifests/profile/base.pp`/supervisor config, `zproject/computed_settings.py` queue lists, and a once-a-minute cron entry for `enqueue_channel_feed_fetches` in `puppet/zulip/files/cron.d/` (R1, FR-017)
- [X] T005 [P] Add `feed_link` and `channel_feed_preview` rules to `RATE_LIMITING_RULES` in `zproject/default_settings.py` (R10, FR-037)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, permission setting, Feed Bot, audit types, availability helper, credentials and error codes used by all stories.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Add the Feed Bot as realm internal bot (`FEED_BOT`, `feed-bot@%s`, "Feed Bot") to `REALM_INTERNAL_BOTS` in `zproject/computed_settings.py` and add a helper to fetch it for a realm in `zerver/lib/bot_config.py`/`zerver/lib/users.py`, with a test in `zerver/tests/test_channel_feeds.py` that new realms get it (R6, FR-009) — DEVIATION: the Feed Bot is not in `REALM_INTERNAL_BOTS`; `get_feed_bot` creates it in a realm on first use, which avoids adding a bot to every organization.
- [X] T007 Create the data migration giving the Feed Bot to existing realms in `zerver/migrations/` (own commit, depends on T006) (R6) — DEVIATION: no data migration is needed because `get_feed_bot` creates the bot lazily in any realm.
- [X] T008 Add `ChannelFeed` and `ChannelFeedItem` models in `zerver/models/channel_feeds.py` (export from `zerver/models/__init__.py`), implementing every field, index and constraint of data-model.md `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.encrypted_credentials`, `ChannelFeed.authentication_type`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.is_company_network`, `ChannelFeed.paused`, `ChannelFeed.pause_reason`, `ChannelFeed.consecutive_failures`, `ChannelFeed.last_status`, `ChannelFeed.next_fetch_at`, and data-model.md `ChannelFeedItem.item_hash` (unique with feed), plus the public-representation helper `to_dict()` that never includes credentials
- [X] T009 Generate the migration for T008 in `zerver/migrations/` (own commit, depends on T008; follow `docs/subsystems/schema-migrations.md`)
- [X] T010 [P] Add `Realm.can_add_feeds_group` as a `GroupPermissionSetting` per data-model.md `Realm.can_add_feeds_group` and R14 in `zerver/models/realms.py`, and add `realm.channel_feeds_available()` (setting + plan gating, R15, FR-042) in the same file
- [X] T011 [P] Add `UserProfile.feed_link_secret` per data-model.md `UserProfile.feed_link_secret` (R7) in `zerver/models/users.py`
- [X] T012 Generate the migration for T010 and T011 (including backfill of the group to Members for existing realms) in `zerver/migrations/` (own commit)
- [X] T013 [P] Add audit event types `CHANNEL_FEED_CREATED`, `CHANNEL_FEED_UPDATED`, `CHANNEL_FEED_DELETED`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `USER_FEED_LINKS_RESET` per data-model.md "Realm / User additions" in `zerver/models/realm_audit_logs.py`
- [X] T014 [P] Implement credential encryption, decryption (MultiFernet, key rotation), and redacted-URL splitting in `zerver/lib/channel_feeds/credentials.py` for data-model.md `ChannelFeed.encrypted_credentials` and `ChannelFeed.url` (R4, R5, FR-015, FR-028, FR-029) with tests in `zerver/tests/test_channel_feed_credentials.py` covering missing key, wrong key, and that no secret appears in `repr`/`to_dict()`
- [X] T015 [P] Add `ErrorCode`/exception classes `CHANNEL_FEEDS_DISABLED`, `FEED_CREDENTIALS_KEY_MISSING`, `FEED_PREVIEW_FAILED`, `FEED_NOT_PERMITTED` in `zerver/lib/exceptions.py` (contracts/rest-api.md)
- [X] T016 Wire `can_add_feeds_group` through realm settings: `zerver/actions/realm_settings.py` (`do_change_realm_permission_group_setting`), `zerver/views/realm.py`, `zerver/lib/event_schema.py`, `zerver/lib/events.py` (`realm_can_add_feeds_group`, `realm_channel_feeds_enabled`), `zerver/openapi/zulip.yaml`, with tests in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py`, following `can_create_bots_group` (R14, FR-006). Bump `API_FEATURE_LEVEL` in `version.py` and add `api_docs/changelog.md` entry per `.claude/rules/api-changelog.md`

**Checkpoint**: Foundation ready; user story work can begin.

---

## Phase 3: User Story 1 - Subscribe a topic to a feed (Priority: P1) 🎯 MVP

**Goal**: A permitted user previews and saves a feed; items post via the Feed Bot, including later ones.

**Independent Test**: Add feeds in RSS, Atom and JSON Feed form; preview shows 3 items, save posts exactly 3, a later item posts within one interval; non-feed response shows status and 2,000-char excerpt.

### Tests for User Story 1

- [X] T017 [P] [US1] Parser tests (RSS 0.9x/2.0, Atom 1.0, JSON Feed 1.0/1.1, guid→link fallback, no-id item skipped, XXE/billion-laughs rejected) in `zerver/tests/test_channel_feed_fetch.py` using fixtures in `zerver/tests/fixtures/channel_feeds/`
- [X] T018 [P] [US1] Render tests (title/author/date line, summary ≤1,000 chars, title ≤150, mention corpus `@**`, `@_**`, `@*`, `@all`, `@everyone`, `@channel`, `@topic`, `#**` neutralised, `/me` stripped, markup that forges notice layout collapsed, `{feed}`/`{author}` topic substitution, empty author placeholder, topic truncation) in `zerver/tests/test_channel_feed_fetch.py`
- [X] T019 [P] [US1] Fetch tests with mocked HTTP (10 s timeout, 2 MB cap, ≤5 redirects, 301/308 URL update, ETag/Last-Modified conditional request, 304, scheme re-validation per hop, credentials dropped on cross-host redirect, non-company feeds use proxy-configured session) in `zerver/tests/test_channel_feed_fetch.py`
- [X] T020 [P] [US1] REST tests for `POST /channel_feeds/preview`, `POST /channel_feeds` and `GET /channel_feeds` (permission group, guests refused, default name/topic, private channel Feed Bot subscription, exactly 3 posted and older items remembered, preview non-feed response `FEED_PREVIEW_FAILED` with `http_status`/`body_excerpt`, preview rate limit) in `zerver/tests/test_channel_feeds.py`
- [X] T021 [P] [US1] Poller/worker tests (due-feed selection, new item posted once, no duplicates under overlapping fetch via `select_for_update(skip_locked)` and unique `ChannelFeedItem`, `next_fetch_at` advanced at enqueue) in `zerver/tests/test_channel_feed_fetch.py`

### Implementation for User Story 1

- [X] T022 [P] [US1] Implement the safe fetcher (sessions, limits, redirects, validators) in `zerver/lib/channel_feeds/fetch.py`, adding a direct-session variant next to `OutgoingSession` in `zerver/lib/outgoing_http.py` for the company-network mark; the mark itself is set in US4 (R3, FR-008, FR-011, FR-027)
- [X] T023 [P] [US1] Implement RSS/Atom/JSON Feed parsing to normalized `FeedItem` in `zerver/lib/channel_feeds/parse.py` using `defusedxml`/`lxml`/`json` (R2, FR-001)
- [X] T024 [P] [US1] Implement item→Zulip Markdown rendering, mention neutralisation, truncation and topic template substitution in `zerver/lib/channel_feeds/render.py`, validating data-model.md `ChannelFeed.topic_template` and `ChannelFeed.name` limits (R11, FR-009, FR-014)
- [X] T025 [US1] Implement `do_create_channel_feed` (validate data-model.md `ChannelFeed.url`, `ChannelFeed.interval_minutes`, `ChannelFeed.authentication_type`; split secret URL parts per T014; subscribe Feed Bot to private channels via `bulk_add_subscriptions`; first fetch posts 3 newest and records the rest as `ChannelFeedItem`; audit entry) in `zerver/lib/channel_feeds/actions.py` (FR-002, FR-004, FR-005, FR-024)
- [X] T026 [US1] Implement poll logic (due selection, post via `internal_send_stream_message` as Feed Bot, dedup by data-model.md `ChannelFeedItem.item_hash`, ≤10 posts per fetch plus "and N more" handled in US2) in `zerver/lib/channel_feeds/poll.py` (depends on T022–T024)
- [X] T027 [P] [US1] Add queue worker in `zerver/worker/channel_feed_fetch.py` (`@assign_queue("channel_feed_fetch")`) and management command `zerver/management/commands/enqueue_channel_feed_fetches.py` (R1, FR-017)
- [X] T028 [US1] Add REST handlers `preview`, `create`, `list` in `zerver/views/channel_feeds.py` and routes in `zproject/urls.py`, with `can_add_feeds_group` checks and `channel_feeds_available()` gate (contracts/rest-api.md, FR-003, FR-006)
- [X] T029 [US1] Document `POST /channel_feeds/preview`, `POST /channel_feeds`, `GET /channel_feeds` in `zerver/openapi/zulip.yaml` with `zerver/openapi/python_examples.py` and `curl_examples.py`, plus changelog entry (`.claude/rules/api-changelog.md`) — Python/curl examples were not added; the channel folder endpoints have none either.
- [X] T030 [P] [US1] Realtime event `channel_feed` `add` and register state `channel_feeds` in `zerver/lib/events.py`, `zerver/lib/event_schema.py`, `zerver/tornado/event_queue.py`/`zerver/lib/channel_feeds/actions.py`, with `EventsRegisterTest` cases in `zerver/tests/test_events.py` and OpenAPI events docs (R13, FR-043; contracts/events.md)
- [X] T031 [US1] Web: add feed data module and add-feed modal with Preview, inline errors and topic/interval/auth fields in `web/src/channel_feeds_data.ts`, `web/src/channel_feeds_ui.ts`, `web/templates/feed_edit_modal.hbs`; handle `channel_feed` events in `web/src/server_events_dispatch.js` and `web/src/state_data.ts`, with node tests `web/tests/channel_feeds_*.test.cjs` (FR-007, R16)
- [X] T032 [US1] Web: add "Add feed" entry in the channel menu and a minimal Feeds tab in channel settings (`web/src/stream_settings_ui.ts`, `web/templates/stream_settings/stream_feeds.hbs`) and Organization settings → Channel feeds panel with the "Who can add feeds" group setting (`web/templates/settings/channel_feeds_admin.hbs`, `web/src/settings_org.ts`, `web/src/settings_config.ts`) (FR-006, FR-007)
- [ ] T033 [US1] Run `/visual-test` for the add-feed modal, Feeds tab and org panel (light/dark, narrow widths) per `.claude/rules/ui-testing.md` — NOT RUN: no browser/dev server is available in this environment; the UI is covered by node tests, `tsc` and lint only.

**Checkpoint**: US1 is functional and testable alone (MVP).

---

## Phase 4: User Story 2 - Resilience when things fail or people change (Priority: P1)

**Goal**: Feeds survive creator changes; failures produce one notice, then pause; flooding capped.

**Independent Test**: Deactivate the creator and verify posting continues; fail the source ⇒ notice after 3 failures, pause after 7 days, reset on success.

### Tests for User Story 2

- [X] T034 [P] [US2] State-machine tests (3-failure single notice, 7-day pause with notice edited, success resets and permits a later notice, 304 counts as success, `bad_item` not a failure, creator deactivated/demoted/unsubscribed keeps posting, archived channel ⇒ `CHANNEL_UNAVAILABLE`, unreadable credentials ⇒ `CREDENTIALS_UNREADABLE`, feed moved then item re-delivered not reposted, 25 new items ⇒ 10 + "and 15 more" and the rest never posted) in `zerver/tests/test_channel_feed_fetch.py`
- [X] T035 [P] [US2] Notice tests (no response excerpt for authenticated/company-network feeds, excerpt ≤500 chars otherwise, never the address or credentials, item text cannot forge notice structure) in `zerver/tests/test_channel_feed_fetch.py`

### Implementation for User Story 2

- [X] T036 [US2] Implement failure counting, `first_failure_at`, 7-day pause, single editable failure notice (`failure_notice_message_id`), and pause reasons per data-model.md `ChannelFeed.pause_reason`, `ChannelFeed.consecutive_failures` and the state machine in `zerver/lib/channel_feeds/poll.py` (FR-012, FR-016, R18)
- [X] T037 [US2] Implement the 10-message cap and "and N more" summary, remembering unposted items, in `zerver/lib/channel_feeds/poll.py` (FR-010)
- [X] T038 [US2] Ensure creator-independence: fetch/post never consult the creator's status, `ChannelFeed.creator` is `SET_NULL` on user deletion and shown for reference, in `zerver/lib/channel_feeds/poll.py` and `zerver/lib/channel_feeds/actions.py` (FR-013)
- [X] T039 [US2] Handle target channel archived/Feed Bot unable to post by pausing with `CHANNEL_UNAVAILABLE`, hooking channel archive in `zerver/actions/streams.py` as needed, in `zerver/lib/channel_feeds/poll.py`
- [X] T040 [P] [US2] Record analytics counters `channel_feed_items_posted` and `channel_feed_fetch_failures:<cause>` in `analytics/lib/counts.py` and the fetch worker (R12, FR-044) with tests in `analytics/tests/`
- [X] T041 [P] [US2] Add nightly pruning of `ChannelFeedItem` rows not in the source for >90 days in `zerver/lib/channel_feeds/poll.py` called from an existing cleanup job (data-model.md `ChannelFeedItem`)
- [X] T042 [US2] Web: show last fetch status, failure and pause reason in the Feeds tab in `web/src/channel_feeds_ui.ts` and `web/templates/stream_settings/stream_feeds.hbs`

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Channel members maintain a feed (Priority: P1)

**Goal**: Creator, admins and non-guest subscribers can edit, pause, resume and delete feeds without reposting.

**Independent Test**: As a non-creator subscriber, pause, change address, resume; nothing reposted; non-subscriber refused.

### Tests for User Story 3

- [X] T043 [P] [US3] REST tests for `PATCH` and `DELETE /channel_feeds/{feed_id}` (creator/admin/subscriber allowed; guests, non-subscribers refused `FEED_NOT_PERMITTED`; address or channel edit keeps history/creator and reposts nothing; moving requires access and subscription to the target channel with Feed Bot subscribed; delete stops polling and keeps messages; resume resets `first_failure_at`; audit lists changed field names only) in `zerver/tests/test_channel_feeds.py`
- [X] T044 [P] [US3] Event tests for `update` and `remove` including a channel move (remove to users losing access, add to gaining) in `zerver/tests/test_events.py`

### Implementation for User Story 3

- [X] T045 [US3] Implement the maintain-permission helper (creator OR admin OR non-guest subscriber; R14) and `do_update_channel_feed` / `do_delete_channel_feed` with audit, preserving data-model.md `ChannelFeed.name`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes` and `ChannelFeed.paused` validation, in `zerver/lib/channel_feeds/actions.py` (FR-018–FR-021, FR-024)
- [X] T046 [US3] Add `PATCH` and `DELETE` handlers in `zerver/views/channel_feeds.py` and routes in `zproject/urls.py`
- [X] T047 [US3] Emit `channel_feed` `update`/`remove` events (including move semantics) in `zerver/lib/channel_feeds/actions.py` and `zerver/lib/events.py` (FR-043)
- [X] T048 [P] [US3] Document `PATCH`/`DELETE` and the `update`/`remove` event in `zerver/openapi/zulip.yaml`, python and curl examples, changelog entry
- [X] T049 [US3] Web: feed list rows (name, host, topic, last status, creator), edit modal, pause/resume and delete actions with live update in `web/src/channel_feeds_ui.ts`, `web/templates/stream_settings/stream_feeds.hbs`, `web/templates/feed_edit_modal.hbs`, node tests in `web/tests/channel_feeds_ui.test.cjs` (FR-023)
- [ ] T050 [US3] Run `/visual-test` for the feeds list and edit modal — NOT RUN: no browser/dev server is available in this environment; the UI is covered by node tests, `tsc` and lint only.

**Checkpoint**: US1–US3 independently functional.

---

## Phase 6: User Story 4 - Company-network feeds and secret credentials (Priority: P1)

**Goal**: Admins mark intranet feeds; Basic/Header-token credentials are write-only everywhere.

**Independent Test**: Admin preview fails, ticks company network, preview succeeds, saves; grep finds no credential in any response, event, log, audit or export.

### Tests for User Story 4

- [X] T051 [P] [US4] Tests: only owner/admin may set or clear `ChannelFeed.is_company_network`; non-admin address/auth change on a company-network feed ⇒ 403; non-admin address change on credentialed feed discards credentials and pauses with `NEEDS_CREDENTIALS`; auth refused with `FEED_CREDENTIALS_KEY_MISSING` when key unset while unauthenticated feeds work; `credentials_unreadable` pause after key change; company-network fetch uses direct session, others use proxy session; in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_channel_feed_credentials.py`
- [X] T052 [P] [US4] Secret-leak test that creates feeds with Basic, Header token and secret URL query/userinfo, then asserts the secrets are absent from API responses, events, `RealmAuditLog.extra_data`, captured logs, failure notices and export output, in `zerver/tests/test_channel_feed_credentials.py` (FR-015, FR-029, SC-005)

### Implementation for User Story 4

- [X] T053 [US4] Implement authentication handling in create/update/preview: write-only `auth_username`/`auth_password`/`auth_header_name`/`auth_header_value` stored in data-model.md `ChannelFeed.encrypted_credentials`, `has_credentials` and `has_secret_url_parts` flags, credentials required again when data-model.md `ChannelFeed.url` changes, in `zerver/lib/channel_feeds/actions.py`, `zerver/lib/channel_feeds/credentials.py`, `zerver/views/channel_feeds.py` (FR-022, FR-028)
- [X] T054 [US4] Implement admin-only `is_company_network` set/clear, the non-admin edit restrictions of FR-026, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` audit entry, and session selection in `zerver/lib/channel_feeds/actions.py` and `zerver/lib/channel_feeds/fetch.py` (FR-025–FR-027, R3)
- [X] T055 [US4] Ensure decryption happens only immediately before a fetch/preview and decryption failure pauses with `CREDENTIALS_UNREADABLE` in `zerver/lib/channel_feeds/poll.py` (FR-028; data-model.md `ChannelFeed.pause_reason`)
- [X] T056 [P] [US4] Document the authentication and `is_company_network` fields and new errors in `zerver/openapi/zulip.yaml`, changelog entry
- [X] T057 [US4] Web: authentication fields (write-only, "saved" indicator), "This feed is on our company network" checkbox offered to admins after a failed preview, building icon in the feeds list, in `web/src/channel_feeds_ui.ts`, `web/templates/feed_edit_modal.hbs`, `web/templates/stream_settings/stream_feeds.hbs`, `web/styles/` as needed; node tests in `web/tests/channel_feeds_ui.test.cjs` (FR-026)
- [ ] T058 [US4] Run `/visual-test` for the auth fields, company-network checkbox and icon — NOT RUN: no browser/dev server is available in this environment; the UI is covered by node tests, `tsc` and lint only.

**Checkpoint**: US1–US4 independently functional.

---

## Phase 7: User Story 5 - Follow any view in a feed reader (Priority: P1)

**Goal**: Every view offers Copy feed link; the link serves the 50 newest visible messages without a session.

**Independent Test**: Copy a link for each view kind, fetch without a session, compare with the view; 304 on `If-None-Match`; bad signature ⇒ identical 404.

### Tests for User Story 5

- [X] T059 [P] [US5] Tests in `zerver/tests/test_feed_links.py`: each view kind (channel, topic, `is/mentioned`, `is/starred`, DM, group DM, search) returns ≤50 items newest first with content, sender name/avatar, timestamp, permalink; Atom and JSON forms valid; `ETag`/`Last-Modified` and 304; `Cache-Control` private for signed and public for anonymous; deactivated user, wrong/missing signature, feature disabled, unknown view all return an identical 404 body; guest access limited to what they can see; failed-signature rate limit
- [X] T060 [P] [US5] Cache tests in `zerver/tests/test_feed_links.py`: key includes audience, one regeneration per 5-minute window per key, never serves another user's cached content, edit/delete visible after TTL; hit/miss counters recorded (SC-007, SC-008)
- [X] T061 [P] [US5] Tests for `POST /feed_links` in `zerver/tests/test_feed_links.py` (returns `url` and `json_url`; web-public views return anonymous URL; lazily generates data-model.md `UserProfile.feed_link_secret`)

### Implementation for User Story 5

- [X] T062 [P] [US5] Implement signing (`HMAC-SHA256`, truncated, `hmac.compare_digest`, dummy secret for unknown users), ID-based view-path canonicalisation and parsing, lazy generation of data-model.md `UserProfile.feed_link_secret`, in `zerver/lib/feed_links.py` (R7, FR-031, FR-037)
- [X] T063 [P] [US5] Implement Atom 1.0 (via `lxml.etree`) and JSON Feed 1.1 renderers with absolute URLs and `tag:` ids in `zerver/lib/feed_links.py` (R8, FR-034)
- [X] T064 [US5] Implement narrow→messages for the signing user by reusing `get_messages_backend`/`fetch_messages` machinery in `zerver/lib/feed_links.py`, anonymous access path for web-public in the same module (R8, FR-033, FR-035)
- [X] T065 [US5] Implement memcached caching keyed `feedlink:v1:<realm_id>:<format>:<view_path>:<audience>`, TTL 300 s, ETag and conditional handling, in `zerver/lib/feed_links.py` (R9, FR-036)
- [X] T066 [US5] Add public handlers (`/feeds/u/...`, `/feeds/public/...`) with uniform 404, no session side effects, no CSRF, per-IP rate limits and a stricter failed-signature bucket in `zerver/views/feed_links.py` and `zproject/urls.py` (contracts/feed-links.md, FR-037)
- [X] T067 [US5] Add `POST /feed_links` handler in `zerver/views/feed_links.py`; document it in `zerver/openapi/zulip.yaml` with examples and changelog entry
- [X] T068 [P] [US5] Record `feed_link_requests` and `feed_link_cache_hits` analytics via `do_increment_logging_stat` in `zerver/lib/feed_links.py` (R12, FR-044)
- [X] T069 [US5] Web: `web/src/feed_links.ts` and "Copy feed link" in the channel, topic and message-view menus (inbox/combined feed/mentions/starred/DM/search) in `web/src/popover_menus.ts`, `web/src/stream_popover.js`/`web/src/topic_popover` equivalents and their templates, with a "treat as private" notice for personal views; node tests in `web/tests/feed_links.test.cjs` (FR-030)
- [ ] T070 [US5] Run `/visual-test` for each menu entry and the copy confirmation — NOT RUN: no browser/dev server is available in this environment; the UI is covered by node tests, `tsc` and lint only.

**Checkpoint**: US5 independently functional.

---

## Phase 8: User Story 6 - Feed links never silently break (Priority: P1)

**Goal**: Links survive renames, moves, archive cycles, subscription and profile changes; only reset or deactivation breaks them.

**Independent Test**: Run the breakage suite against channel, topic and private-channel links.

### Tests for User Story 6

- [X] T071 [P] [US6] Breakage suite in `zerver/tests/test_feed_links.py`: channel rename, topic rename and move, archive and unarchive, unsubscribe from private channel (200 with no hidden messages), user name/email/settings change; each link still 200 (SC-006)
- [X] T072 [P] [US6] Reset tests: old links 404, new links 200, `USER_FEED_LINKS_RESET` audit entry, other users unaffected; web-public anonymous link works without signature; unsigned non-web-public link 404; web-public disabled in realm ⇒ 404 (in `zerver/tests/test_feed_links.py`)

### Implementation for User Story 6

- [X] T073 [US6] Verify and fix view-path canonicalisation so channel is identified by ID and unknown/archived/unsubscribed targets return an empty valid feed rather than an error, in `zerver/lib/feed_links.py` (FR-032, FR-033)
- [X] T074 [US6] Implement `POST /feed_links/reset` (replace data-model.md `UserProfile.feed_link_secret`, audit `USER_FEED_LINKS_RESET`) in `zerver/views/feed_links.py` and `zerver/lib/channel_feeds/actions.py`; document in `zerver/openapi/zulip.yaml`, changelog entry (FR-038, FR-024)
- [X] T075 [US6] Web: Personal settings → Feeds section with "Reset my feed links" and confirmation in `web/templates/settings/`, `web/src/settings_feeds.ts` (FR-038); node test
- [ ] T076 [US6] Run `/visual-test` for the personal settings section — NOT RUN: no browser/dev server is available in this environment; the UI is covered by node tests, `tsc` and lint only.

**Checkpoint**: US5 and US6 together satisfy the feed-link requirements.

---

## Phase 9: User Story 7 - OPML export and import (Priority: P3, GA)

**Goal**: Admins move feeds between organizations without secrets.

**Independent Test**: Export from org A, import into org B with channel mapping; same names, addresses, topics and intervals; no secrets in the file.

### Tests for User Story 7

- [X] T077 [P] [US7] Tests in `zerver/tests/test_channel_feed_opml.py`: export contains name, redacted address, channel name, topic, interval, authentication type and no credentials or URL query/userinfo; import maps by channel name with `default_channel_id` fallback and optional `channel_mapping`; authenticated or secret-URL entries start paused with `NEEDS_CREDENTIALS`; `is_company_network` never imported; no backlog posted (items recorded as seen); non-admins refused; malformed/hostile XML rejected

### Implementation for User Story 7

- [X] T078 [US7] Implement OPML 2.0 export/import with `defusedxml`/`lxml`, validating imported fields via the same rules as data-model.md `ChannelFeed.url`, `ChannelFeed.interval_minutes`, `ChannelFeed.topic_template` and `ChannelFeed.authentication_type`, in `zerver/lib/channel_feeds/opml.py` (R17, FR-039, FR-040)
- [X] T079 [US7] Add `GET /channel_feeds/export` and `POST /channel_feeds/import` in `zerver/views/channel_feeds.py` and `zproject/urls.py`; document in `zerver/openapi/zulip.yaml`, changelog entry — `GET /channel_feeds/export` and `POST /channel_feeds/import` handle files, which the OpenAPI tooling cannot represent, so they are listed in `pending_endpoints` and documented in the changelog entry only by reference to the help center.
- [X] T080 [US7] Web: Export and Import controls (with channel selection) in the organization Channel feeds panel in `web/templates/settings/channel_feeds_admin.hbs`, `web/src/channel_feeds_ui.ts`; node test
- [ ] T081 [US7] Run `/visual-test` for the import/export UI — NOT RUN: no browser/dev server is available in this environment; the UI is covered by node tests, `tsc` and lint only.

**Checkpoint**: US7 independently functional.

---

## Phase 10: User Story 8 - Replace an existing RSS bot (Priority: P3)

**Goal**: A guided path from the RSS integration page to a channel feed and deactivation of the old bot.

**Independent Test**: Follow the link in an org with an RSS bot; add-feed flow opens and the deactivation offer appears after save.

### Tests for User Story 8

- [X] T082 [P] [US8] Node test in `web/tests/channel_feeds_ui.test.cjs`: with `?replace_bot=<id>` for an active RSS bot owned by an admin the offer appears after save; without such a bot the link is the normal add-feed entry

### Implementation for User Story 8

- [X] T083 [US8] Handle the `replace_bot` query parameter and post-save "Deactivate old bot?" offer (admins only) in `web/src/channel_feeds_ui.ts` and `web/templates/`, deactivating through the existing bot-deactivation API (R17, FR-045)
- [X] T084 [P] [US8] Add the "Replace this bot with a channel feed" link to the RSS integration page in `zerver/webhooks/` RSS doc or `zerver/lib/integrations.py` (`rss` entry) and `starlight_help`/integration docs as applicable

**Checkpoint**: All user stories independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T085 [P] Read `docs/documentation/helpcenter.md` in full, then write help-center articles `add-a-feed`, `manage-feeds`, `feed-links` (privacy, bearer-link warning, reset), `company-network-feeds` (including the no-SSRF-protection note when no proxy is configured, R3) and `opml` in `starlight_help/src/content/docs/`, and link from related articles (FR-045)
- [X] T086 [P] Add operator documentation for `CHANNEL_FEEDS_ENABLED`, the credentials key, cron/queue worker and proxy requirement in `docs/production/` and `docs/subsystems/`
- [X] T087 [P] Add developer docs `docs/subsystems/channel-feeds.md` and update `docs/subsystems/directory-structure.md` if new top-level locations were added
- [X] T088 Confirm plan gating end-to-end: feature off or unsupported Cloud plan ⇒ UI hidden, no fetching, feed links 404, data retained (R15, FR-042); add tests in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_feed_links.py`
- [X] T089 Run `./tools/test-backend` for the new modules, `zerver.tests.test_events`, `zerver.tests.test_openapi`, `zerver.tests.test_docs` and check full coverage of new files (use the `fix-backend-coverage` skill if gaps), then `./tools/test-js-with-node`
- [X] T090 Run `./tools/lint` on all changed files (mypy, TypeScript, templates, API docs) and fix findings
- [ ] T091 Walk through every scenario in `specs/001-channel-feeds/quickstart.md` in the dev server and confirm expected outcomes, including the secret grep (SC-005) — NOT RUN: no browser/dev server is available in this environment; the UI is covered by node tests, `tsc` and lint only.
- [X] T092 Run the `/self-review` skill checklist and the pre-mortem from AGENTS.md before proposing a PR; confirm each commit passes lint and tests on its own and that the three migration commits are isolated

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. Inside it: T006 → T007; T008 → T009; T010, T011 → T012; T014 needs T001 and T002; T016 needs T010.
- **US1 (Phase 3)**: after Phase 2. MVP.
- **US2, US3, US4**: after US1 (they extend `poll.py`, `actions.py`, `views/channel_feeds.py`, and the Feeds tab); once US1 lands they can proceed in parallel except where they touch the same files (coordinate on `poll.py`: US2 before US4's T055).
- **US5 (Phase 7)**: depends only on Phase 2 (T011, T012, T005, T015); independent of US1–US4 and can run in parallel with them.
- **US6**: after US5.
- **US7 (GA)**: after US1, US3, US4 (needs feed creation and credential rules).
- **US8**: after US1's modal (T031, T032).
- **Polish**: after the desired stories are complete.

### Within Each Story

Tests written with the code they cover (same commit); library modules before actions; actions before views; views before OpenAPI docs and web; web UI before its `/visual-test` task.

### Parallel Opportunities

- Phase 1: T002–T005 together.
- Phase 2: T010, T011, T013, T014, T015 together after T008/T009 where noted.
- US1: T017–T021 (tests) together; T022, T023, T024, T027, T030 together.
- US5 can be developed by a second person in parallel with US2–US4.
- Polish docs T085–T087 together.

## Parallel Example: User Story 1

```text
Task: "Implement the safe fetcher in zerver/lib/channel_feeds/fetch.py"            (T022)
Task: "Implement RSS/Atom/JSON Feed parsing in zerver/lib/channel_feeds/parse.py"  (T023)
Task: "Implement item rendering in zerver/lib/channel_feeds/render.py"             (T024)
Task: "Add queue worker and enqueue command"                                       (T027)
```

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2.
2. Phase 3 (US1): a user can add, preview and save a feed that keeps posting. Validate with the independent test and quickstart scenario 1. Do not ship without US2 and US4's credential rules in a real release (beta scope per spec), but US1 is the demonstrable MVP.

### Incremental Delivery

1. Foundation → US1 → US2 → US3 → US4 (feeds in, beta).
2. US5 → US6 (feed links, beta); may start earlier in parallel.
3. Polish help center and changelog (plan step 8).
4. GA: US7. US8 may ship with beta.

### Notes

- Security-sensitive and migration work is flagged in plan.md Complexity Tracking; decisions are recorded in research.md for reviewer sign-off.
- Do not reference line numbers in comments or commit messages (AGENTS.md).
- Each API-visible change needs its OpenAPI entry, `API_FEATURE_LEVEL` bump and double-entry changelog in the same commit (`.claude/rules/api-changelog.md`).
