---

description: "Task list for Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, feed-links.md, events.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires tests in the same commit as each server change, so each story has test tasks. Write them alongside (or before) the implementation they cover.

**Organization**: Tasks are grouped by user story. Paths follow plan.md "Source Code". Zulip rules apply: each commit is a minimal coherent idea, with tests and docs included (see plan.md commit sequence).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US8)
- `data-model.md` citations take the form `data-model.md` `Entity.field`; they point to the canonical constraint and are not restated here.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, settings and skeleton modules

- [X] T001 Add the `feedparser` dependency via the repo's requirements workflow (`pyproject.toml`, then regenerate `uv.lock`/requirements files per `docs/subsystems/dependencies.md`)
- [X] T002 [P] Add `ENABLE_CHANNEL_FEEDS` (default True) and the `FEED_BOT` internal-bot definition (`feed-bot@%s`, "Feed Bot") in `zproject/default_settings.py` and `zproject/computed_settings.py` (research.md D1, D14)
- [X] T003 [P] Add the `channel_feed_encryption_key` secret (`get_secret`) in `zproject/config.py`/`zproject/computed_settings.py`, the dev key in `zproject/dev-secrets.conf` generation (`scripts/setup/generate_secrets.py`), and the `[feeds] company_network_proxy` option reader (research.md D3, D7)
- [X] T004 [P] Create the empty package `zerver/lib/channel_feeds/__init__.py` and module stubs `fetch.py`, `parse.py`, `render.py`, `poll.py`, `permissions.py`, `opml.py`, `secrets.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, permission setting, audit types, bot, and the shared helpers every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create `ChannelFeed` and `ChannelFeedItem` models in `zerver/models/channel_feeds.py` and export them from `zerver/models/__init__.py`; implement every field, choice, index and unique constraint in `data-model.md` `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.auth_type`, `ChannelFeed.auth_identifier`, `ChannelFeed.auth_secret_encrypted`, `ChannelFeed.pause_reason`, `ChannelFeed.last_fetch_status`, `ChannelFeed.next_fetch_time`, `ChannelFeedItem.item_hash`, and the `(feed, item_hash)` unique constraint of `ChannelFeedItem`
- [X] T006 Add `Realm.can_add_feeds_group` (per `data-model.md` Realm / UserProfile additions, as a `GroupPermissionSetting` following `docs/subsystems/new-feature-tutorial.md`; research.md D8) in `zerver/models/realms.py`, including `REALM_PERMISSION_GROUP_SETTINGS` and its default-group handling in `zerver/lib/user_groups.py`/`zerver/actions/realm_settings.py`
- [X] T007 Add `UserProfile.feed_link_secret` (per `data-model.md` `UserProfile.feed_link_secret`) and `UserProfile.can_add_feeds()` in `zerver/models/users.py`
- [X] T008 Generate the schema migration `zerver/migrations/08xx_channel_feeds.py` for T005–T007 (new tables and columns; batched backfill of unique `feed_link_secret` for existing users; backfill of `can_add_feeds_group` to the Members system group) and run `./tools/check-schemas`/migration lint per `docs/subsystems/schema-migrations.md`
- [X] T009 [P] Add `AuditLogEventType` values `CHANNEL_FEED_CREATED/UPDATED/DELETED/COMPANY_NETWORK_CHANGED` and `USER_FEED_LINKS_RESET` in `zerver/models/realm_audit_logs.py`, plus `zerver/lib/` audit-logging helper usage notes (research.md D13)
- [X] T010 [P] Implement secret encryption helpers (Fernet encrypt/decrypt, `FeedEncryptionNotConfiguredError`, `redact(text, known_secrets)`) in `zerver/lib/channel_feeds/secrets.py` (research.md D7) with unit tests in `zerver/tests/test_channel_feeds_secrets.py`
- [X] T011 [P] Implement the single permission helper `can_manage_feed(user, feed)` (creator / realm admin / current subscriber of `feed.channel`) and `can_user_add_feeds` in `zerver/lib/channel_feeds/permissions.py` (research.md D8; FR-016)
- [X] T012 Implement lazy Feed Bot creation (`get_or_create_feed_bot(realm)`) and subscription of the bot to a private channel (`bulk_add_subscriptions`) in `zerver/lib/channel_feeds/permissions.py` or `zerver/actions/channel_feeds.py` (research.md D1; FR-005, FR-013)
- [X] T013 [P] Add the `FeedsDisabledError`/error classes and `JsonableError` codes `FEEDS_DISABLED`, `FEED_ENCRYPTION_NOT_CONFIGURED`, `FEED_PERMISSION_DENIED`, `FEED_CHANNEL_INACCESSIBLE`, `FEED_COMPANY_NETWORK_ADMIN_ONLY`, `FEED_CREDENTIALS_REQUIRED_FOR_DESTINATION_CHANGE`, `FEED_INVALID_URL` in `zerver/lib/exceptions.py` (contracts/rest-api.md "Errors")
- [X] T014 Add model/migration tests (constraints, defaults, uniqueness of `(feed, item_hash)`, `feed_link_secret` uniqueness) in `zerver/tests/test_channel_feeds_models.py`

**Checkpoint**: Foundation ready — user story work can begin

---

## Phase 3: User Story 1 - Subscribe a topic to an external feed (Priority: P1) 🎯 MVP

**Goal**: A permitted user previews and saves a feed; the three newest items post as Feed Bot; later polls post only new items.

**Independent Test**: Serve a test RSS/Atom/JSON Feed, Preview → Save → 3 posts; append an item, poll once → exactly one new post; poll again → none (quickstart scenario 1, 2).

### Tests for User Story 1

- [X] T015 [P] [US1] Parser tests for RSS, Atom and JSON Feed fixtures (guid/id/link fallback, skipped items counted, DOCTYPE/ENTITY rejection) in `zerver/tests/test_channel_feeds_parse.py` with fixtures under `zerver/tests/fixtures/channel_feeds/`
- [X] T016 [P] [US1] Fetch tests (timeout, 2 MB cap, ≤5 redirects re-validated per hop, 301/308 updates URL, conditional validators, http/https only) using mocked HTTP in `zerver/tests/test_channel_feeds_fetch.py`
- [X] T017 [P] [US1] Rendering tests (message shape, 1,000-char truncation, topic template `{feed}`/`{author}`, empty/over-long topic fallback, mention-syntax escaping) in `zerver/tests/test_channel_feeds_render.py`
- [X] T018 [US1] API tests for `POST /channel_feeds/preview` and `POST /channel_feeds` covering acceptance scenarios 1–8 (3 initial posts, older recorded, unparseable preview shows status + 2,000 chars, private channel, permission refusal, ≤10 posts + "and N more", no duplicates on re-poll, `@**all**` yields no mention flags) in `zerver/tests/test_channel_feeds.py`

### Implementation for User Story 1

- [X] T019 [P] [US1] Implement `parse_feed(bytes, content_type)` for RSS/Atom (feedparser, DTD/entity rejection) and JSON Feed 1.0/1.1, returning normalized items with `item_hash` per `data-model.md` `ChannelFeedItem.item_hash`, in `zerver/lib/channel_feeds/parse.py` (research.md D4; FR-001)
- [X] T020 [P] [US1] Implement `FeedSession(OutgoingSession)` and the shared `fetch_feed(feed_settings)` (timeout 10 s, 2 MB streamed cap, manual redirects ≤5, scheme check, conditional headers, auth header/Basic applied only at fetch time, validators saved per `data-model.md` `ChannelFeed.url`, `ChannelFeed.last_fetch_status`) in `zerver/lib/channel_feeds/fetch.py` (research.md D3; FR-003, FR-008, FR-009)
- [X] T021 [P] [US1] Implement item → message rendering and topic-template expansion with HTML→Markdown (`convert_html_to_markdown`), truncation and mention-syntax escaping in `zerver/lib/channel_feeds/render.py`; topic length rule per `data-model.md` `ChannelFeed.topic_template` (research.md D5; FR-010, FR-015)
- [X] T022 [US1] Implement `post_new_items(feed, items)` (insert `ChannelFeedItem` rows with `bulk_create(ignore_conflicts=True)` first, post only newly inserted, cap 10 + "and N more", first-save posts 3 newest and records the rest, `acting_user=None`) in `zerver/lib/channel_feeds/poll.py` (research.md D5, D6; FR-006, FR-011, FR-014)
- [X] T023 [US1] Implement `do_create_channel_feed` (validates channel access, URL, encryption key presence for authenticated feeds, subscribes Feed Bot, encrypts secret, defaults name/topic/interval, schedules `next_fetch_time` with jitter, posts initial items) and audit entry in `zerver/actions/channel_feeds.py` (FR-002, FR-005, FR-040)
- [X] T024 [US1] Implement views `POST /json/channel_feeds/preview` and `POST /json/channel_feeds` and `GET /json/channel_feeds` (feed serializer built from an explicit allow-list; secrets never serialized) in `zerver/views/channel_feeds.py`, with URL routes in `zproject/urls.py`
- [X] T025 [US1] Implement the scheduler management command `zerver/management/commands/poll_channel_feeds.py` (`--once`, jittered `next_fetch_time`, exits idle when `ENABLE_CHANNEL_FEEDS` is off) and the queue worker `zerver/worker/channel_feeds.py` (queue `channel_feeds`, `select_for_update(skip_locked=True)`, still-due check, conditional fetch, post new items); register the queue in `zerver/lib/queue.py`/`zerver/worker/` listing (research.md D2)
- [X] T026 [P] [US1] Add the supervisor program for the scheduler in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` plus `scripts/restart-server`, `scripts/stop-server`, and `scripts/lib/check_rabbitmq_queue.py` entries; update `tools/` dev process list if needed
- [X] T027 [US1] Worker and scheduler tests (new item posted once, overlapping polls don't duplicate, jitter bounds, `--once`) in `zerver/tests/test_channel_feed_worker.py`
- [X] T028 [US1] Web: data module `web/src/channel_feeds.ts` (state, add/preview API calls) and the Add-a-feed modal (`dialog_widget`; address, auth type, channel, topic, interval, Preview, Save) in `web/src/channel_feeds_ui.ts` and `web/templates/add_channel_feed_modal.hbs`, with styles in `web/styles/`; follow `.claude/rules/frontend.md` and `.claude/rules/css.md`
- [X] T029 [US1] Web: entry points — channel menu item and the organization settings "Channel feeds" panel (`web/src/settings_channel_feeds.ts`, `web/templates/settings/channel_feeds_admin.hbs`, settings overlay registration) (FR-007)
- [X] T030 [P] [US1] Node tests for the new web modules in `web/tests/channel_feeds.test.cjs` (run `./tools/test-js-with-node channel_feeds`)
- [X] T031 [US1] Visual verification of the Add-a-feed flow in light/dark theme and narrow screens per `.claude/skills/visual-test/SKILL.md` and `.claude/rules/ui-testing.md`; add a puppeteer test in `web/e2e-tests/channel-feeds.test.ts`

**Checkpoint**: User Story 1 is functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Keep feeds running when people change (Priority: P1)

**Goal**: Feeds survive creator changes; failures surface as one notice and then a pause.

**Independent Test**: Deactivate/demote/unsubscribe the creator → feed still posts; force 3 failures → one notice; set `first_failure_time` 7 days back → paused and notice edited (quickstart scenarios 3, 4).

### Tests for User Story 2

- [X] T032 [P] [US2] Tests in `zerver/tests/test_channel_feed_worker.py`: creator deactivated/demoted/unsubscribed still polled and displayed (`ChannelFeed.creator` SET_NULL behaviour per `data-model.md`); 3-failure single notice with status + 500-char redacted excerpt; no repeat notice; 7-day pause edits the notice; success resets counters; archived/unavailable channel pauses with `channel_unavailable`

### Implementation for User Story 2

- [X] T033 [US2] Implement failure bookkeeping in `zerver/lib/channel_feeds/poll.py`: update `consecutive_failures`, `first_failure_time`, `last_fetch_status`/`last_fetch_detail` per `data-model.md` `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_time`, `ChannelFeed.last_fetch_detail`; reset on success (FR-012)
- [X] T034 [US2] Implement the single failure notice (post once at 3 failures, store `failure_notice_message_id`, edit on pause via `do_update_message`), redacting known credentials with `redact()`, in `zerver/actions/channel_feeds.py` (FR-012, FR-020)
- [X] T035 [US2] Implement automatic pause (`failures_7_days`, `channel_unavailable`) and channel-archive/delete hooks that pause affected feeds in `zerver/actions/channel_feeds.py` and `zerver/actions/streams.py` (edge case: channel archived/deleted)
- [X] T036 [US2] Ensure poll/post paths never depend on creator state (no `creator` lookups in `poll.py`/worker) and the UI/serializer keeps showing `creator_id` after deactivation in `zerver/views/channel_feeds.py` (FR-013)

**Checkpoint**: Stories 1 and 2 work independently

---

## Phase 5: User Story 5 - Follow any Zulip view in a feed reader (Priority: P1)

**Goal**: Signed Atom/JSON feed links for any narrow the user can open, surviving renames, with request-time access checks and safe caching.

**Independent Test**: Copy a link for a topic and for @-mentions; `curl` without cookies; rename channel/topic, unsubscribe, re-fetch; reset links and confirm 404 (quickstart scenario 6).

### Tests for User Story 5

- [X] T037 [P] [US5] Signing/resolution tests (stable-ID canonical keys, rename/move survival, constant-time compare, identical 404 for bad signature/deactivated user/malformed narrow/disabled feature) in `zerver/tests/test_feed_links.py`
- [X] T038 [P] [US5] Access and content tests (50 newest, edits reflected, deletions removed, lost access → valid feed without inaccessible messages, guest/limited-history, two users' `is/mentioned` views isolated) in `zerver/tests/test_feed_links.py`
- [X] T039 [P] [US5] Cache tests (per-user for personal and private/limited-history views, shared only for provably identical access class, ETag/`If-None-Match`/`If-Modified-Since` → 304, one render per period) in `zerver/tests/test_feed_links.py`

### Implementation for User Story 5

- [X] T040 [US5] Implement narrow-path → stable-ID resolution and canonical view keys (`channel:{id}`, `topic:{channel_id}`, `user:{id}:{view}[…]`, DM participant IDs) and HMAC signing/verification with `hmac.compare_digest` in `zerver/lib/feed_links.py` (research.md D9; FR-028, FR-035)
- [X] T041 [US5] Implement request-time message fetching via `NarrowBuilder`/`fetch_messages` (`num_before=50`) for the signing user and Atom/JSON Feed 1.1 rendering (HTML content, sender name/avatar, updated-on-edit timestamp, permalink) in `zerver/lib/feed_links.py` (FR-031)
- [X] T042 [US5] Implement access-class cache keys and storage (5 min TTL, content-version component, ETag/Last-Modified, hit/miss counters) in `zerver/lib/feed_links.py` (research.md D10; FR-034)
- [X] T043 [US5] Implement the `/feeds/{user_id}/{signature}/{narrow_path}.atom|.json` view with uniform 404 handling, `Cache-Control: private, max-age=300`, and `ENABLE_CHANNEL_FEEDS` check in `zerver/views/feed_links.py`; add routes in `zproject/urls.py` outside session/CSRF requirements (FR-032)
- [X] T044 [US5] Implement `POST /json/users/me/feed_links/reset` (regenerate `feed_link_secret`, audit `USER_FEED_LINKS_RESET`, invalidate cache) in `zerver/views/feed_links.py` and `zerver/actions/user_settings.py` (FR-030, FR-040)
- [X] T045 [US5] Web: `web/src/feed_links.ts` building the link from the current narrow (user id + server-provided signing material or signature endpoint) and "Copy feed link" entries in the narrow view menus (`web/src/popover_menus.ts`, templates), offered only for supported/openable views; include `feed_link` data in page/`/register` state as needed (FR-027)
- [X] T046 [US5] Web: "Reset my feed links" control with confirmation in personal settings (`web/src/settings_account.ts` or notifications panel and its template)
- [X] T047 [P] [US5] Node tests in `web/tests/feed_links.test.cjs` and visual verification of the menu entry/reset control per `.claude/skills/visual-test/SKILL.md`

**Checkpoint**: Feed links work independently of feeds-in

---

## Phase 6: User Story 3 - Channel members maintain feeds (Priority: P2)

**Goal**: Creator, admins and channel subscribers can list/edit/pause/resume/delete feeds without reposting or leaking secrets.

**Independent Test**: As a non-creator subscriber, pause, change address, resume; confirm no reposts and unchanged creator (quickstart scenario 4).

### Tests for User Story 3

- [X] T048 [P] [US3] API tests in `zerver/tests/test_channel_feeds.py`: PATCH/DELETE permissions (creator, admin, subscriber allowed; others refused), history preserved across address edit and channel move, move refused without destination access, secrets absent from every response and event, secret cleared on host/auth-type change unless new secret supplied, list filtered to accessible channels
- [X] T049 [P] [US3] Event tests for `channel_feed` add/update/remove in `zerver/tests/test_events.py` and schema entries checked by `zerver/lib/event_schema.py`

### Implementation for User Story 3

- [X] T050 [US3] Implement `do_update_channel_feed` and `do_delete_channel_feed` in `zerver/actions/channel_feeds.py` (editable fields per FR-017; secret replacement/clearing per `data-model.md` `ChannelFeed.auth_secret_encrypted`; destination-channel access check; Feed Bot subscription on move; audit with changed field names only) (FR-016–FR-022)
- [X] T051 [US3] Implement `PATCH`/`DELETE /json/channel_feeds/{feed_id}` using `can_manage_feed` in every view in `zerver/views/channel_feeds.py` and routes in `zproject/urls.py`
- [X] T052 [US3] Implement `channel_feed` events (`add|update|remove`), `channel_feeds` in `/register` state, and per-user field filtering in `zerver/lib/events.py`, `zerver/lib/event_types.py`, `zerver/lib/event_schema.py`, `zerver/tornado/` event dispatch (contracts/events.md)
- [X] T053 [US3] Web: Channel settings → "Feeds" tab (name, host, topic, last status, creator) with edit/pause/resume/delete, wired to events, in `web/src/channel_feeds_ui.ts`, `web/src/stream_settings_ui.ts`, and templates under `web/templates/stream_settings/` (FR-019)
- [X] T054 [P] [US3] Node tests for event handling in `web/tests/channel_feeds.test.cjs`; visual verification of the Feeds tab (long names/hosts, empty state, dark theme)

**Checkpoint**: Stories 1–3 independently functional

---

## Phase 7: User Story 4 - Intranet feeds via company-network marking (Priority: P2)

**Goal**: Admin-only company-network flag routes fetches through the operator-provisioned proxy; restricted address edits and limited failure detail.

**Independent Test**: As admin, preview internal address (fails), tick the option (succeeds), save; non-admin cannot set/clear or change address (quickstart scenario 5).

### Tests for User Story 4

- [X] T055 [P] [US4] Tests in `zerver/tests/test_channel_feeds.py`: only admins set/clear `ChannelFeed.on_company_network`; non-admin address edit refused; unset proxy → `not_configured` pause/status; failure detail limited for members and full for admins (FR-026); audit entry on change; import-path coverage is in T069

### Implementation for User Story 4

- [X] T056 [US4] Route `on_company_network` feeds through `[feeds] company_network_proxy` in `FeedSession` (no in-process bypass; `not_configured` status when unset) in `zerver/lib/channel_feeds/fetch.py` (research.md D3; FR-023)
- [X] T057 [US4] Enforce admin-only mark and address changes, `FEED_COMPANY_NETWORK_ADMIN_ONLY`, and `COMPANY_NETWORK_CHANGED` audit in `zerver/actions/channel_feeds.py`/`zerver/views/channel_feeds.py` (FR-021, FR-023, FR-025)
- [X] T058 [US4] Limit `last_fetch_detail` and notice/preview excerpts for company-network feeds to status + generic category for non-admins, full excerpt for admins only, in `zerver/lib/channel_feeds/poll.py`, serializer, and event filtering (FR-026)
- [X] T059 [US4] Web: preview offer "This feed is on our company network" after connection failure, edit-form checkbox for admins, and building icon in the feeds panels (`web/src/channel_feeds_ui.ts`, templates) (FR-024)
- [X] T060 [P] [US4] Document the company-network proxy option and the encryption key in `docs/production/` (new section) and `docs/production/settings.md` as applicable

**Checkpoint**: Company-network feeds work end to end

---

## Phase 8: User Story 8 - Instance and organization controls (Priority: P3)

**Goal**: Org-level "Who can add feeds", server-wide switch, and key requirement.

**Independent Test**: Change the setting and observe permission changes; disable the switch; remove the key and confirm authenticated feeds are refused.

### Tests for User Story 8

- [X] T061 [P] [US8] Tests in `zerver/tests/test_realm.py` and `zerver/tests/test_channel_feeds.py`: default Members group, guests/everyone group refused, `PATCH /realm` accepts `can_add_feeds_group`, `ENABLE_CHANNEL_FEEDS=False` blocks add/preview/links and idles the daemon, missing key rejects only authenticated feeds

### Implementation for User Story 8

- [X] T062 [US8] Wire `can_add_feeds_group` through `PATCH /realm`, realm events/`state_data`, and `zerver/lib/events.py` (contracts/events.md second bullet) in `zerver/views/realm.py`, `zerver/actions/realm_settings.py`, `zerver/lib/event_schema.py`
- [X] T063 [US8] Apply the `ENABLE_CHANNEL_FEEDS` gate in views, feed-link endpoint, worker and daemon (404/`FEEDS_DISABLED`) in `zerver/views/channel_feeds.py`, `zerver/views/feed_links.py`, `zerver/worker/channel_feeds.py`
- [X] T064 [US8] Web: "Who can add feeds" dropdown in organization permissions settings (`web/src/settings_org.ts`, `web/templates/settings/organization_permissions_admin.hbs`) and hide add-feed entry points for users outside the group
- [X] T065 [P] [US8] Add the setting to `zerver/openapi/zulip.yaml` realm properties and `/register` docs (with T072)

**Checkpoint**: Controls complete

---

## Phase 9: User Story 6 - Public feeds for web-public channels (Priority: P3)

**Goal**: Unsigned feed links for web-public channels/topics.

**Independent Test**: Fetch a web-public topic link without credentials; a non-web-public view without signature → 404; stops working when channel stops being web-public.

### Tests for User Story 6

- [X] T066 [P] [US6] Tests in `zerver/tests/test_feed_links.py`: unsigned web-public channel and topic links, 404 when not (or no longer) web-public, `public` cache audience, `Cache-Control: public, max-age=300`

### Implementation for User Story 6

- [X] T067 [US6] Implement `/feeds/public/{narrow_path}.atom|.json` using `is_web_public_narrow` and `get_web_public_streams_queryset` in `zerver/lib/feed_links.py` and `zerver/views/feed_links.py`, with route in `zproject/urls.py` (FR-033)
- [X] T068 [US6] Web: offer the unsigned link in "Copy feed link" for web-public views in `web/src/feed_links.ts`

**Checkpoint**: Public feed links work

---

## Phase 10: User Story 7 - Export and import feeds (Priority: P3, GA)

**Goal**: Admin OPML 2.0 export/import without secrets.

**Independent Test**: Export from org A, import into org B with a different channel set; unmatched land in the fallback channel; credentialed feeds paused; file has no secrets.

### Tests for User Story 7

- [X] T069 [P] [US7] Tests in `zerver/tests/test_channel_feeds_opml.py`: export content and absence of secrets, import channel matching and fallback, credentialed imports paused with `needs_credentials`, `on_company_network` cleared unless admin sets it, DTD/entity rejection, non-admin refused

### Implementation for User Story 7

- [X] T070 [US7] Implement OPML 2.0 generation and hardened parsing in `zerver/lib/channel_feeds/opml.py` (research.md D12; FR-036, FR-037)
- [X] T071 [US7] Implement `GET /json/export/channel_feeds` and `POST /json/import/channel_feeds` (`fallback_channel_id`) in `zerver/views/channel_feeds.py` and routes in `zproject/urls.py`; add admin UI buttons in `web/src/settings_channel_feeds.ts` and its template

**Checkpoint**: All stories complete

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, API docs, metrics, and verification

- [X] T072 Document all endpoints and events in `zerver/openapi/zulip.yaml` with `API_FEATURE_LEVEL` bump in `version.py` and matching entry in `api_docs/changelog.md`, plus examples in `zerver/openapi/python_examples.py` (follow `.claude/rules/api-changelog.md`; contracts/rest-api.md, contracts/events.md); run `zerver.tests.test_openapi`
- [X] T073 [P] Help center articles `starlight_help/src/content/docs/channel-feeds.mdx` and `feed-links.mdx`, with sidebar/index and cross-links; read `docs/documentation/helpcenter.md` first
- [X] T074 [P] Developer docs: `docs/subsystems/channel-feeds.md` (architecture, queue, daemon) and production notes in `docs/production/` if not covered by T060; update `docs/subsystems/directory-structure.md` if required
- [X] T075 Add analytics `CountStat`s (`feeds_posted::day`, `feed_fetch_failures:cause`, `feed_link_requests::day`, cache hit/miss, feeds per realm) in `analytics/lib/counts.py` with migration and tests in `analytics/tests/` (research.md D13; FR-043)
- [X] T076 [P] Verify FR-042: confirm no `plan_type` gating anywhere in new code (`git grep plan_type zerver/lib/channel_feeds zerver/views/channel_feeds.py zerver/views/feed_links.py`) and record the result in the PR description
- [X] T077 Security review pass on SSRF handling, secret handling (grep logs/serializers/audit for secrets), mention escaping, and signed-link/cache isolation; flag security-sensitive and migration items for maintainer discussion per AGENTS.md "When to Pause and Discuss"
- [X] T078 Run `./tools/lint`, `./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_feed_links zerver.tests.test_channel_feed_worker zerver.tests.test_openapi`, `./tools/test-js-with-node`, and the quickstart.md manual scenarios; fix failures
- [X] T079 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) and organize work into the plan.md commit sequence

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories → **Polish (11)**
- US1 (feeds in core) is the base for US2, US3, US4 and US7; US5 (feed links) and US6 depend only on Foundational (US6 builds on US5's `feed_links.py`)
- US8 backend wiring (T062–T063) can start after Foundational, but T063 touches files from US1/US5 so merge after them

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies
- **US2 (P1)**: extends US1's `poll.py`/worker (needs T022, T025)
- **US5 (P1)**: after Foundational; independent of US1–US4
- **US3 (P2)**: needs US1 actions/views (T023, T024)
- **US4 (P2)**: needs US1 fetch/actions (T020, T023) and US3 edit path (T050) for address-edit rules
- **US8 (P3)**: needs T006; UI part needs US1 entry points
- **US6 (P3)**: needs US5 (T040–T043)
- **US7 (P3, GA)**: needs US1 actions and US4 company-network rules

### Within Each Story

- Tests alongside or before implementation; models → lib → actions → views → web UI
- Commit per plan.md sequence; each commit passes lint and tests

### Parallel Opportunities

- Phase 1: T002, T003, T004
- Phase 2: T009, T010, T011, T013 after models exist (T009/T010/T013 don't need them)
- US1: T015–T017 tests; T019, T020, T021 (different files); T026, T030
- US5 can run fully in parallel with US1–US4 (different files: `zerver/lib/feed_links.py`, `zerver/views/feed_links.py`, `web/src/feed_links.ts`)
- T060, T073, T074 documentation tasks in parallel

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Parser tests in zerver/tests/test_channel_feeds_parse.py"           # T015
Task: "Fetch tests in zerver/tests/test_channel_feeds_fetch.py"            # T016
Task: "Rendering tests in zerver/tests/test_channel_feeds_render.py"       # T017

# Library modules together:
Task: "parse_feed in zerver/lib/channel_feeds/parse.py"                    # T019
Task: "fetch_feed in zerver/lib/channel_feeds/fetch.py"                    # T020
Task: "render in zerver/lib/channel_feeds/render.py"                       # T021
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1) → STOP and validate with quickstart scenarios 1–2
3. Add US2 (failure handling) before any real deployment, since it is also P1

### Incremental Delivery (Beta, target 2027-03-29)

1. Setup + Foundational
2. US1 → US2 → US5 (all P1); US5 may proceed in parallel with US1/US2
3. US3 and US4 (P2), then US8 and US6 (P3) to complete the beta scope
4. Polish (docs, API docs, metrics)

### GA (target 2027-06-07)

- US7 (OPML export/import) after beta, plus any follow-ups from beta feedback

---

## Notes

- Decisions made without user input (no one was available): tests are included because `AGENTS.md` mandates them; US8 is ordered after US3/US4 despite the spec's P3 tie with US6/US7 because it gates rollout; US5 (P1) is placed before the P2 stories.
- [P] tasks touch different files with no incomplete dependencies
- Do not mention line numbers in comments or commit messages; reference symbols
- Avoid: vague tasks, same-file conflicts, cross-story dependencies that break independence

## Implementation notes

Decisions made during implementation where the design left room, and deviations from the task list:

- `channel_feeds` is included in `/register` state only when the client asks for the `channel_feed` or `channel_feeds` event types explicitly. The web app loads feeds with `GET /json/channel_feeds` when a feeds panel opens and keeps them current through `channel_feed` events, which avoids extra queries on every page load.
- The web app gets feed links from `POST /json/users/me/feed_links`, so the signing secret never reaches the client. For web-public channels, "Copy feed link" gives the unsigned public link.
- `can_add_feeds_group` only allows system groups (Members, Full members, Moderators, Administrators, Owners), and is shown as a dropdown in organization permissions.
- Creating a feed requires a successful fetch and parse. OPML import creates feeds without fetching, authenticated feeds start paused as `needs_credentials`, and the first poll of an imported feed posts the three newest items.
- `last_fetch_detail` for company-network feeds is only sent to administrators.
- The "feeds per realm" gauge in T075 was not added; the four logging stats were.
- `feed_link_secret` is excluded from realm exports and regenerated on import. The `ChannelFeed` and `ChannelFeedItem` tables are listed as non-exported, since they hold encrypted credentials and server-specific polling state; administrators can use the OPML export instead.
- The OpenAPI tooling now ignores binary multipart properties as parameters, treats other multipart properties as form data, and skips JSON examples and return-value tables for file-download responses (`/export/channel_feeds`).
- T031, T047 and T054 visual verification: `web/e2e-tests/channel-feeds.test.ts` and node tests were written and the node suite passes, but the Puppeteer run could not complete in this environment because the test server's health check needs memcached. Visual verification of light/dark themes and narrow screens still needs to be done in a full development environment.
