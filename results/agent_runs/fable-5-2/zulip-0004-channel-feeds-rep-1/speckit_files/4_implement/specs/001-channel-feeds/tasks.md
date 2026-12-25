---

description: "Task list for implementing Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but plan.md's Constitution Check takes its gates from `AGENTS.md` ("Tests with every server change", "each commit carries its tests") and plan.md names the test modules. Test tasks therefore sit next to the code they cover and land **in the same commit** as that code; they are not written first.

**Organization**: Tasks are grouped by user story so each story can be implemented and verified on its own. Phase order follows spec priority (US1, US2, US3, US4, US5); plan.md's "Implementation sequence" steps are noted per phase so commits stay in the planned order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US5)
- Every task names the files it touches. `R-nn` refers to research.md, `FR-nnn`/`A-nn`/`SC-nnn` to spec.md.

## Path Conventions

Existing monorepo, paths from the repository root: Django app in `zerver/`, settings in `zproject/`, web app in `web/`, operations in `puppet/` and `scripts/`, documentation in `starlight_help/`, `api_docs/` and `docs/` (plan.md "Project Structure").

## Before starting: decisions awaiting confirmation

plan.md "Complexity Tracking" requires these to be confirmed before `/speckit-implement`. Nobody was available during task generation, so the tasks below implement the recorded decision in each case and name the item, so a different answer changes only the tasks listed.

| Item | Recorded decision | Tasks affected |
|---|---|---|
| R-05 (FR-004) | Feed Bot is cross-realm and is **not** subscribed to private channels | T006, T007, T008 |
| R-10 (SC-008) | Only `shared-channel` and `web-public` responses are stored; "90% reused" applies to many readers of one channel | T041, T042, T044 |
| R-18 (FR-033) | **Copy feed link** for DM and search views needs new menu placement | T050 (do not start without a design answer) |
| A-01 to A-13 | Spec assumptions that tighten the PRD | all stories |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings, the secret and test fixtures that every later phase reads. No behavior change. (plan.md sequence step 1, settings part)

- [X] T001 Add `CHANNEL_FEEDS_ENABLED = True`, `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK = False`, `CHANNEL_FEEDS_COMPANY_NETWORK_RANGES: list[str] = []` to `zproject/default_settings.py`, and the four rate-limit domains of R-12 (`feed_link_by_ip`, `feed_link_by_user`, `channel_feed_preview_by_user`, `channel_feed_create_by_user`) to `DEFAULT_RATE_LIMITING_RULES` in the file where that dict is defined (find it with `git grep DEFAULT_RATE_LIMITING_RULES zproject/`); document the three settings as commented entries in `zproject/prod_settings_template.py`
- [X] T002 Generate `channel_feeds_credentials_key` in `scripts/setup/generate_secrets.py` (production and `--development`) and load it in `zproject/computed_settings.py` as an optional secret, so a missing key leaves the setting `None` instead of failing startup (R-07)
- [X] T003 [P] Create sample inputs in `zerver/tests/fixtures/channel_feeds/`: RSS 0.91, RSS 2.0, Atom 1.0, JSON Feed 1.0 and 1.1 feeds with at least 15 items each; a feed whose items lack `guid`/`id`, lack a link, and lack everything; a hostile feed (mention, wildcard-mention and group-mention syntax, `<script>`, `javascript:` and `data:` links, control characters and a `✔ ` prefix in title and author); an HTML page that is not a feed; an XML file with a DOCTYPE and entity expansion

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Prep refactors, the Feed Bot, the data model and the fetch/parse/format library. None of this is reachable by a user yet. (plan.md sequence steps 1 to 4)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Exception: US2 needs only T001, T004, T009, T011, T012 and T014.

### Prep refactors (each its own commit, no behavior change)

- [X] T004 [P] Split `parse_narrow_url` in `zerver/lib/url_decoding.py` so its term loop can be called with a bare view path (the part after `#narrow/`) and returns the same terms as today for a full URL; keep the existing function's behavior identical and extend `zerver/tests/test_url_decoding.py` for the path entry point (R-08)
- [X] T005 [P] Add a keyword-only option to `internal_prep_stream_message` (and thread it through the functions it calls in `zerver/actions/message_send.py` and the rendering call they use) that renders the message with mention processing off, so the prepared message has no mentioned users, groups or wildcard whatever its content; default keeps today's behavior. Test in `zerver/tests/test_message_send.py` with content containing user, silent, group and wildcard mention syntax (R-04 layer 2, FR-015)

### Feed Bot (plan.md sequence step 2)

- [X] T006 Add `FEED_BOT = "feed-bot@zulip.com"` to `zproject/default_settings.py`, and its `INTERNAL_BOTS` entry and `CROSS_REALM_BOT_EMAILS` membership to `zproject/computed_settings.py` (data-model.md "Changes to existing models and settings"); confirm `create_internal_realm` in `zerver/lib/server_initialization.py` creates it on new servers and update any test that enumerates cross-realm bots (`git grep -n "NOTIFICATION_BOT" zerver/tests web/tests` to find them)
- [X] T007 Add a data migration in `zerver/migrations/` that creates the Feed Bot account in the internal realm on existing servers (idempotent; no-op when the internal realm does not exist yet), following how earlier migrations created system bots; read `docs/subsystems/schema-migrations.md` first (R-05)
- [X] T008 Add a test in `zerver/tests/test_channel_feeds.py` that the Feed Bot exists, is a cross-realm bot, appears in `cross_realm_bots` of `POST /register`, and can post into a private channel with `internal_send_stream_message` without being subscribed (R-05; this is the recorded deviation from FR-004)

### Models, group setting, audit types, export (plan.md sequence step 3)

- [X] T009 Create `zerver/models/channel_feeds.py` and export from `zerver/models/__init__.py` the four models exactly as defined in data-model.md, with constants in the repository's `IntegerChoices`/class-constant style:
  - `ChannelFeed` per data-model.md `ChannelFeed.realm`, `ChannelFeed.stream`, `ChannelFeed.creator`, `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.feed_title`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.auth_type`, `ChannelFeed.auth_header_name`, `ChannelFeed.is_company_network`, `ChannelFeed.paused`, `ChannelFeed.paused_reason`, `ChannelFeed.needs_credentials`, `ChannelFeed.http_etag`, `ChannelFeed.http_last_modified`, `ChannelFeed.next_fetch_time`, `ChannelFeed.last_fetch_time`, `ChannelFeed.last_fetch_status`, `ChannelFeed.last_error_code`, `ChannelFeed.last_http_status`, `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_time`, `ChannelFeed.failure_notice_message_id`, `ChannelFeed.date_created`, plus the two indexes listed under the table
  - `ChannelFeedCredential` per data-model.md `ChannelFeedCredential.feed`, `ChannelFeedCredential.origin`, `ChannelFeedCredential.ciphertext`, `ChannelFeedCredential.nonce`
  - `ChannelFeedItem` per data-model.md `ChannelFeedItem.feed`, `ChannelFeedItem.item_key`, `ChannelFeedItem.message`, `ChannelFeedItem.first_seen`, plus its unique constraint
  - `FeedLinkSecret` per data-model.md `FeedLinkSecret.user_profile`, `FeedLinkSecret.secret`, `FeedLinkSecret.date_changed`
- [X] T010 Add `Realm.can_add_channel_feeds_group` to `zerver/models/realms.py` per data-model.md "Changes to existing models and settings" and R-13 (entry in `Realm.REALM_PERMISSION_GROUP_SETTINGS`: default Members, Everyone not allowed, Nobody allowed), and wire it everywhere an existing realm group setting such as `can_create_bots_group` is wired on the server (`git grep -n can_create_bots_group zerver/ zproject/` — realm creation in `zerver/actions/create_realm.py`, `zerver/lib/events.py`, `zerver/lib/event_types.py`, `zerver/views/realm.py`, import/export, `zerver/openapi/zulip.yaml` for `PATCH /realm`, `POST /register` and the `realm` `update_dict` event)
- [X] T011 Generate the schema migrations in `zerver/migrations/` for T009 and T010: tables for the four models, and the three-step add-nullable / backfill-Members-system-group / set-non-null sequence for `Realm.can_add_channel_feeds_group` used by earlier realm group settings (depends on T009, T010)
- [X] T012 [P] Add `CHANNEL_FEED_CREATED = 950`, `CHANNEL_FEED_UPDATED = 951`, `CHANNEL_FEED_DELETED = 952`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED = 953`, `USER_FEED_LINKS_RESET = 960` to `AuditLogType` in `zerver/models/realm_audit_logs.py` (R-15)
- [X] T013 Extend `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` for `can_add_channel_feeds_group` (default Members; a group containing guests / Everyone rejected; Nobody accepted; `realm` `update_dict` event), and bump `API_FEATURE_LEVEL` in `version.py` with the matching entries in `api_docs/changelog.md` and `**Changes**` notes in `zerver/openapi/zulip.yaml` per `.claude/rules/api-changelog.md`. This is the feature's single feature-level bump (R-14): later API tasks add to this same changelog entry and reuse this level
- [X] T014 Organization export/import in `zerver/lib/export.py` and `zerver/lib/import_realm.py`: export `ChannelFeed` and `ChannelFeedItem` with ID remapping for channel, creator and message; add `ChannelFeedCredential` and `FeedLinkSecret` to `NON_EXPORTED_TABLES`; on import set `paused`, `paused_reason=NEEDS_CREDENTIALS`, `needs_credentials=True` and `auth_type` kept for feeds whose `auth_type` is not `NONE`, and clear `is_company_network` (data-model.md `ChannelFeed.needs_credentials`, `ChannelFeed.paused_reason`, `ChannelFeed.is_company_network`, `ChannelFeedCredential` rules, `FeedLinkSecret` note; R-16). Test in `zerver/tests/test_import_export.py`, including that a sentinel credential and a feed-link secret appear nowhere in the export directory (FR-024, FR-042)

### Fetch, parse, format, credentials library (plan.md sequence step 4)

- [X] T015 [P] Implement `zerver/lib/channel_feeds/parse.py` (new package with `__init__.py`): RSS 0.9x/2.0 and Atom 1.0 through `defusedxml` with DTDs, entities and external references forbidden, JSON Feed 1.0/1.1 through `json`, producing `ParsedFeed`/`ParsedItem` dataclasses (title, link, author, date, summary HTML, identity); item identity and the stored key per R-03 and data-model.md `ChannelFeedItem.item_key`; items newest first; a response that is not a feed raises a typed error mapped to `not_a_feed` (FR-001, edge case "items without an identifier or link")
- [X] T016 Tests for T015 in `zerver/tests/test_channel_feed_parse.py` using the fixtures of T003: each format, each identity fallback, skipped items, republished and reordered items yield the same keys, DOCTYPE/entity file rejected without expansion, non-feed HTML rejected
- [X] T017 [P] Implement `zerver/lib/channel_feeds/credentials.py`: AES-GCM encrypt/decrypt of `{username, password}` or `{value}` with `channel_feeds_credentials_key`, associated data and storage per data-model.md `ChannelFeedCredential.ciphertext`, `ChannelFeedCredential.nonce`, `ChannelFeedCredential.origin`; an origin helper returning `scheme://host:port`; a `credentials_available()` check; decryption failure (missing or changed key, different origin) raises one typed error mapped to `credentials_unavailable` that carries no detail; a `redact()` helper that removes a feed's secret values from arbitrary text (R-07, R-17, FR-025)
- [X] T018 Implement `zerver/lib/channel_feeds/format.py`: item → message content in the layout of contracts/events.md "Feed Bot message contract" (summary through `ZulipMarkdownConverter` from `zerver/lib/markdown/from_html.py`, cut at 1,000 characters; title and item links only for `http`/`https`); neutralization of user, silent, group and wildcard mention syntax in all feed-derived text; topic from `ChannelFeed.topic_template` with `{feed}`/`{author}` filled, control characters removed, leading `RESOLVED_TOPIC_PREFIX` stripped, cut with `truncate_topic`; the "and N more" message; failure-notice and auto-pause-notice bodies showing the address host only, the HTTP status or error, and at most 500 characters of the response inside a fence from `fenced_code.get_unused_fence`, after `redact()` (R-04, R-17, FR-014 to FR-018; depends on T017)
- [X] T019 Tests for T018 in `zerver/tests/test_channel_feed_parse.py`: the FR-014 example renders as specified; for every mention form the rendered message has no mentioned user, group or wildcard; non-http links never become links; a response excerpt containing backtick fences, `<script>` and `@**all**` stays inside the code block; topic cleaning and length; a sentinel credential echoed in a response body is absent from the notice
- [X] T020 Implement `zerver/lib/channel_feeds/fetch.py`, public-feed path: `OutgoingSession` with role `"channel_feed"`; own redirect loop (`allow_redirects=False`, at most 5 hops, each hop re-validated); streamed body counted after content decoding and stopped at 2 MB; one 10-second wall-clock deadline for the whole fetch; conditional request headers from data-model.md `ChannelFeed.http_etag`, `ChannelFeed.http_last_modified` and `304` handling; credentials attached only to a hop whose origin equals `ChannelFeedCredential.origin`; a result type carrying parsed feed or one error code of R-17, HTTP status, a body excerpt, the final URL and whether a permanent redirect was seen; a Smokescreen denial mapped to `unreachable_from_internet`. When no proxy is in effect, connect through an in-process `requests` adapter that resolves once, checks every resolved address (IPv4-mapped IPv6 unwrapped) and connects to the checked address with `trust_env` off, in "public addresses only" mode (R-01, R-02 mechanism; FR-009 to FR-011, FR-027)
- [X] T021 Tests for T020 in `zerver/tests/test_channel_feed_fetch.py` with `responses`: timeout, oversized and compressed-oversized bodies, 6 redirects, `304`, proxy denial code, credentials present on the same-origin hop and absent after a cross-host and a cross-scheme redirect, and — with no proxy configured — refusal of loopback, private, link-local, `169.254.169.254`, IPv4-mapped IPv6 and decimal/octal host forms both directly and as a redirect target (SC-009 for unmarked feeds)
- [X] T022 Implement `zerver/lib/channel_feeds/validation.py` and `zerver/lib/channel_feeds/permissions.py`:
  - validation shared by add, edit and import, per data-model.md "Validation" and the constraints of `ChannelFeed.url`, `ChannelFeed.name`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.auth_type`, `ChannelFeed.auth_header_name`; task-specific addition: header names are also checked against the deny-list and for header-injection characters (R-07)
  - permissions per R-13: `user_can_add_channel_feeds` (non-guest and in `can_add_channel_feeds_group`), `access_channel_feed_for_read` (channel metadata access; inaccessible feed raises the same error as an unknown ID), `is_channel_feed_maintainer`, `can_see_channel_feed_url` (active creator, owner or administrator), and `check_channel_feed_update_allowed(actor, feed, changed_fields)` as the only place that decides edits (rows of the table in contracts/rest-api.md `PATCH /channel_feeds/{feed_id}`); destination posting check through `access_stream_for_send_message`; `channel_feeds_company_network_allowed()` returning the server switch forced false when `settings.CORPORATE_ENABLED`; a guard raising when `CHANNEL_FEEDS_ENABLED` is false
- [X] T023 Unit tests for T022 in `zerver/tests/test_channel_feeds.py`: each validation rule, and a table-driven test of `check_channel_feed_update_allowed` over actor (owner, administrator, member in group, member outside group, active creator, deactivated creator, non-subscribed member, guest subscriber) × changed field

**Checkpoint**: Foundation ready. `./tools/test-backend zerver.tests.test_channel_feed_parse zerver.tests.test_channel_feed_fetch zerver.tests.test_channel_feeds zerver.tests.test_import_export` and `./tools/lint` pass. Nothing is user-reachable.

---

## Phase 3: User Story 1 - Add a feed to a channel topic (Priority: P1) 🎯 MVP

**Goal**: A permitted member previews and saves a feed from the web app; the Feed Bot posts the three newest items and then each new item once per polling interval.

**Independent Test**: quickstart.md scenario 1 — add a fixture feed to a channel, see the preview, save, see three messages; add an item to the fixture and see exactly one new message after a `fetch_channel_feeds` cycle; re-run and see none.

(plan.md sequence steps 5, 6 and 9, create/list/run parts)

### Backend for User Story 1

- [X] T024 [US1] Create `zerver/actions/channel_feeds.py` with: the API representation of a feed exactly as data-model.md "API representation of a feed" (one serializer for lists, register state and events, with `url_host` and no `url`); `record_and_post_feed_items(feed, parsed_feed, initial)` which locks the feed row, inserts `ChannelFeedItem` rows for unseen keys and, in the same transaction, sends messages only for rows it inserted — the three newest when `initial`, otherwise at most 10 followed by one "and N more" message, all other new items stored with a null `ChannelFeedItem.message` — using the mention-free option of T005 and asserting the prepared message has no mentions; `do_create_channel_feed(...)` which stores the feed, the encrypted credential row when given, `ChannelFeed.next_fetch_time`, `ChannelFeed.feed_title`, a `CHANNEL_FEED_CREATED` audit entry (feed ID and channel ID only) and sends the `add` event to `can_access_stream_metadata_user_ids` (R-06, R-14, FR-006, FR-013, FR-016)
- [X] T025 [US1] Add `channel_feed` events and register state: schemas for `add`/`update`/`remove` in `zerver/lib/event_types.py`; `channel_feeds`, `server_channel_feeds_enabled` and `server_channel_feeds_company_network_allowed` in `fetch_initial_state_data` and all three ops in `apply_event` in `zerver/lib/events.py` (including dropping a channel's feeds on the channel `delete` event); feeds of a newly accessible channel sent next to the channel-creation event in `send_stream_creation_events_for_previously_inaccessible_streams` in `zerver/actions/streams.py` (contracts/events.md "Recipients" and "POST /register")
- [X] T026 [US1] Create `zerver/views/channel_feeds.py` with `GET /channel_feeds` (optional `stream_id`), `GET /channel_feeds/{feed_id}` (`url` only when `can_see_channel_feed_url`), `POST /channel_feeds/preview` (without `feed_id` and `is_company_network` handling, which US3 and US4 add) and `POST /channel_feeds`, each following the parameter list, check order, rate-limit domain, success shape and `CHANNEL_FEED_FETCH_FAILED` error shape of contracts/rest-api.md; creation calls `realm.ensure_not_on_limited_plan()` (FR-053) and runs the live fetch before creating; routes in `zproject/urls.py`
- [X] T027 [US1] Tests in `zerver/tests/test_channel_feeds.py` for acceptance scenarios 1, 2, 4, 5, 6 and 7 of US1: preview success and failure shapes (status + first 2,000 characters as a plain string); three posted and the rest remembered; refusal for guests, users outside the group, channels the actor cannot post in, inaccessible channels (same error as unknown), limited plan, feature disabled, missing credentials key with authentication, `http` with authentication; rate limits; `add` event recipients for public and private channels; the feed keeps posting after its creator is deactivated, changes role and unsubscribes; a sentinel password appears in no response, event or audit entry
- [X] T028 [US1] Add `channel_feed` event tests to `zerver/tests/test_events.py` (`add`, register state, a user gaining and losing channel access) and document the four endpoints, the event and the three register fields in `zerver/openapi/zulip.yaml` with `**Changes**` notes at the feature level of T013, adding lines to that level's entry in `api_docs/changelog.md` and the endpoints to the API docs sidebar under `api_docs/`; `./tools/test-backend zerver.tests.test_openapi` and `./tools/test-api` pass
- [X] T029 [US1] Add `apply_fetch_result(feed, result)` to `zerver/actions/channel_feeds.py` for the success path: call `record_and_post_feed_items`, store validators, `ChannelFeed.last_fetch_time`, `ChannelFeed.last_fetch_status`, `ChannelFeed.feed_title`, reset the failure fields, apply a permanent redirect to `ChannelFeed.url` for a feed without credentials, and send an `update` event only when the public status changed; on failure store `ChannelFeed.last_error_code`, `ChannelFeed.last_http_status`, `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_time` and status only (notices and auto-pause are T046) (FR-009, FR-012, R-17)
- [X] T030 [US1] Create the queue worker `zerver/worker/channel_feeds.py` for queue `channel_feeds` (fetch one feed by ID, skip if paused, deleted, realm deactivated or feature disabled, call `apply_fetch_result`) and the scheduler `zerver/management/commands/fetch_channel_feeds.py` shaped like `deliver_scheduled_messages` (claim due feeds with `SELECT … FOR UPDATE SKIP LOCKED` on `ChannelFeed.next_fetch_time`, advance it by `ChannelFeed.interval_minutes` before releasing, enqueue IDs; does nothing when `CHANNEL_FEEDS_ENABLED` is false) (R-06)
- [X] T031 [US1] Tests in `zerver/tests/test_channel_feeds.py` for US1 scenario 3 and SC-003: a new item is posted exactly once across repeated cycles; republished, reordered and content-changed items are not reposted; 14 new items → 10 messages + "and 4 more" + all remembered; `304` costs no parsing; two workers on the same feed post once; a paused feed and a feed in a deactivated realm are not claimed; scheduler advances `next_fetch_time`
- [X] T032 [P] [US1] Deploy the scheduler and queue: `[program:zulip_fetch_channel_feeds]` in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, the `channel_feeds` queue worker in `puppet/zulip/manifests/app_frontend_base.pp`, entries in `scripts/restart-server`, `scripts/stop-server` and `tools/run-dev`, and the log file in `puppet/zulip/templates/logrotate/zulip.template.erb` — mirroring each `deliver_scheduled_messages` occurrence
- [X] T033 [US1] Add `LoggingCountStat` `channel_feed_items_posted::day` to `analytics/lib/counts.py`, increment it where items are posted in `zerver/actions/channel_feeds.py`, and test in `analytics/tests/test_counts.py` (R-15, FR-052)

### Web app for User Story 1

- [X] T034 [US1] Create the data store `web/src/channel_feeds.ts` (zod schema matching data-model.md "API representation of a feed", `initialize`, add/update/remove, lookup by channel, removal of a channel's feeds), add `channel_feeds`, `realm_can_add_channel_feeds_group`, `server_channel_feeds_enabled` and `server_channel_feeds_company_network_allowed` to `web/src/state_data.ts`, initialize in `web/src/ui_init.js`, dispatch `channel_feed` events in `web/src/server_events_dispatch.js` and `web/src/server_event_types.ts`; node tests in `web/tests/channel_feeds.test.cjs`, `web/tests/dispatch.test.cjs` and event fixtures in `web/tests/lib/events.cjs`
- [X] T035 [US1] Build the add-feed modal in `web/src/channel_feeds_ui.ts` with template `web/templates/channel_feed_modal.hbs` and styles in `web/styles/channel_feeds.css`: address, channel picker (channels the user can see), name and topic (filled from the preview's `feed_title`), interval (5/15/30/60), authentication type with its fields (password and token inputs never prefilled), **Preview** showing up to three rendered items or the failure status with `response_excerpt` inserted as text (never as HTML), **Save** enabled after a successful preview; server errors shown inline. Follow `.claude/rules/frontend.md` and `.claude/rules/css.md`
- [X] T036 [US1] Add **Add a feed** to the channel menu in `web/src/stream_popover.ts` and its popover template under `web/templates/popovers/left_sidebar/`, shown only when `server_channel_feeds_enabled` and the user passes the client-side `can_add_channel_feeds_group` check, opening the modal of T035 with the channel preselected
- [X] T037 [US1] Add a read-only **Feeds** panel to channel settings in `web/src/channel_feeds_ui.ts` with template `web/templates/stream_settings/channel_feeds_panel.hbs`, wired into `web/src/stream_settings_ui.ts` and `web/templates/stream_settings/stream_settings.hbs`: name, address host, topic, last fetch status and creator for each feed of the channel, live-updating from the store, with an empty state and an **Add feed** button under the same condition as T036 (FR-022; maintenance actions are T049)
- [X] T038 [US1] Add **Organization settings → Channel feeds** in `web/src/settings_channel_feeds.ts` with template `web/templates/settings/channel_feeds_admin.hbs`, registered in `web/src/settings_sections.ts` and `web/templates/settings/admin_tab.hbs` (and the settings sidebar template next to it): the **Who can add feeds** group picker (administrators only, same component as other realm group settings), the list of feeds the user can access across channels, and **Add feed** (FR-048 first half; edit/pause/delete arrive with T049)
- [X] T039 [US1] Verify US1 UI with the `/visual-test` skill following `.claude/rules/ui-testing.md` (modal, preview success and failure with a hostile non-feed page, channel menu item, panel, organization section; light and dark themes, narrow widths, a translated language, long feed names and hosts), then run quickstart.md scenario 1 and `./tools/test-js-with-node`

**Checkpoint**: US1 works end to end and is the MVP for "feeds in".

---

## Phase 4: User Story 2 - Follow any Zulip view in a feed reader (Priority: P1)

**Goal**: Any user copies a feed link for a view they can open; the link returns the 50 newest messages that user may read at the moment of each request, as Atom or JSON Feed, and never errors because access changed.

**Independent Test**: quickstart.md scenario 2 — copy links for a private channel topic and for @-mentions, fetch them with `curl` without cookies, remove access and confirm `200` with zero entries and a generic title; tampered links return byte-identical `404`s.

Independent of US1: needs only T001, T004, T009, T011, T012 and T014 from earlier phases. (plan.md sequence steps 8 and 9, feed-link parts)

### Backend for User Story 2

- [X] T040 [US2] Create `zerver/lib/feed_links.py`, signing part: get-or-create and replace the row of data-model.md `FeedLinkSecret.secret` (random, set `FeedLinkSecret.date_changed`); view-path ↔ narrow conversion using the path entry point of T004 (channel operands must start with the channel ID, DM operands are user-ID slugs, operators `near`, `with` and `id` rejected); `canonical_narrow` and `sig` exactly as contracts/feed-links.md "Address"; constant-time verification that uses a dummy secret when the user does not exist; URL building for `.atom`, `.json` and the parameter-free public form (R-08, FR-034, FR-042)
- [X] T041 [US2] Add to `zerver/lib/feed_links.py` the access decision and content: `fetch_messages` for the link's user (`num_before=50`, newest anchor) → `bulk_access_messages` → `messages_for_ids`; web-public path with `fetch_messages(user_profile=None, is_web_public_query=True)` only after `realm.allow_web_public_streams_access()`, `is_spectator_compatible` and current web-public status pass; a decision object saying whether the view is accessible, its class (`shared-channel`, `web-public`, or not storable per R-10) and its title, with channel and topic names read only after access passed; the single generic empty feed for inaccessible, nonexistent and invalid-for-this-user views (R-09, FR-036, FR-037, FR-040)
- [X] T042 [US2] Add to `zerver/lib/feed_links.py` the builders and reuse: Atom 1.0 through `django.utils.feedgenerator` and JSON Feed 1.1, with the per-entry fields, absolute links and uploaded-file rule of contracts/feed-links.md "Content"; strong `ETag` and `Last-Modified`; a store/lookup function for the Django cache (300 s) whose required argument is the decision object of T041 and which refuses any class other than `shared-channel` and `web-public` (R-10, FR-039, FR-041, plan.md pre-mortem row 1)
- [X] T043 [US2] Create `zerver/actions/feed_links.py` with `do_reset_feed_links(user_profile, acting_user)` (replace the secret, `USER_FEED_LINKS_RESET` audit entry) and `zerver/views/feed_links.py` with `POST /feed_links` (any user including guests; refused when the requester cannot currently open the narrow or it uses an unsupported operator; response shape per contracts/rest-api.md), `POST /users/me/feed_links/reset`, and `GET /feed/<view path>.(atom|json)` as a plain Django view outside `/json` and `/api` that ignores cookies and sessions and follows the decision order table of contracts/feed-links.md step by step, returning one module-level fixed `404` response for every refusal and the headers of "Formats and headers", with conditional `304` only after the decision order passed; routes in `zproject/urls.py`; refuse all three when `CHANNEL_FEEDS_ENABLED` is false (FR-035, FR-038, FR-043)
- [X] T044 [US2] Tests in `zerver/tests/test_feed_links.py`, one test per acceptance scenario of US2 plus:
  - for each view type (channel, topic, mentions, starred, DM, group DM, search): content equals what `GET /messages` returns for that user; works with no session
  - access is re-decided on every request: unsubscribing from a private channel, losing history access, becoming a guest, channel made private — the **very next** response changes while a stored `shared-channel` response exists (FR-041)
  - lost access, never had access, unknown channel ID and someone else's DM return byte-identical generic empty feeds with no channel, topic or user name (FR-037)
  - altered `sig`, altered `u`, another user's view, another realm's user on this host, reset link, deactivated user, deactivated realm, only one of `u`/`sig`, bad suffix, public link to a non-web-public channel: identical status, body and headers (FR-035)
  - two users requesting `is/mentioned` and `is/starred` back to back each get only their own messages, and nothing is written to the cache for those views (FR-041, SC-005)
  - links survive channel rename, archive/unarchive, topic rename, user name/email change, and slug text changes (SC-006)
  - `.atom` ↔ `.json` with one signature; `If-None-Match` → `304`; `Cache-Control` per link kind; both rate limits → `429` with `Retry-After`
  - edited and deleted messages are reflected after the stored response expires; public link refused on the next request after the channel stops being web-public
  - the secret and `sig` appear in no API response, event or `POST /register` payload
- [X] T045 [US2] Document `POST /feed_links` and `POST /users/me/feed_links/reset` in `zerver/openapi/zulip.yaml` with `**Changes**` notes at the feature level of T013, add lines to that level's entry in `api_docs/changelog.md`, and add both endpoints to the API docs sidebar under `api_docs/`; `./tools/test-backend zerver.tests.test_openapi` and `./tools/test-api` pass
- [X] T046 [US2] Keep `sig` out of logs: add `location /feed/` to `puppet/zulip/files/nginx/zulip-include-frontend/app` with a log format recording `$uri` instead of the request line (define the format where the other nginx log formats are defined under `puppet/zulip/`), scrub the `sig` query parameter in the request data sent by `zproject/sentry.py`, and log the requester as `feed-link:<user id>` in the view of T043; test the Django log line in `zerver/tests/test_feed_links.py` (R-11, FR-043)
- [X] T047 [US2] Add `LoggingCountStat` `feed_link_requests:reuse:day` (subgroups `reused`/`built`) to `analytics/lib/counts.py`, increment it in `zerver/views/feed_links.py`, and test in `analytics/tests/test_counts.py` (R-15, FR-052, SC-008)

### Web app for User Story 2

- [X] T048 [US2] Create `web/src/feed_links.ts`: call `POST /json/feed_links` for a narrow, copy `url` to the clipboard with the existing copy-feedback pattern, and when `public_url` is non-null offer both the personal and the public link with wording that the personal link lets anyone holding it read that view as the user; node tests in `web/tests/feed_links.test.cjs`
- [X] T049 [US2] Add **Copy feed link** to the channel menu (`web/src/stream_popover.ts`), topic menu (`web/src/topic_popover.ts`) and the left-sidebar view menus for @-mentions and starred messages (`web/src/left_sidebar_navigation_area_popovers.ts`), with their templates under `web/templates/popovers/left_sidebar/`; shown to all users including guests, only for views the user can currently open and only when `server_channel_feeds_enabled` (FR-033, US2 scenario 10)
- [X] T050 [US2] **Blocked on design decision R-18 — do not implement before it is answered.** Add **Copy feed link** for DM conversations, group DMs and search views. Recommended placement recorded in research.md R-18: the DM row popover in the left sidebar and the message view header for search and DM views (`web/src/` modules and `web/templates/` files for those two surfaces, using `web/src/feed_links.ts`). Present the constraint and options to the user as `AGENTS.md` "What Not To Do" requires; until then FR-033 is met for these views through the API only
- [X] T051 [US2] Add a **Feeds** block with **Reset my feed links** (confirmation dialog stating that every previously copied link stops working) to personal settings in `web/src/settings_account.ts` and `web/templates/settings/account_settings.hbs`, calling `POST /json/users/me/feed_links/reset` (FR-038)
- [X] T052 [US2] Verify US2 UI with the `/visual-test` skill following `.claude/rules/ui-testing.md` (each menu item as member and as guest, the two-link dialog on a web-public channel, the reset block and its confirmation; both themes, a translated language), then run quickstart.md scenario 2 including the `diff` of `404` responses and the concurrent `is/mentioned` check

**Checkpoint**: US1 and US2 both work independently. This is the beta's two P1 halves.

---

## Phase 5: User Story 3 - Maintain a feed you live with (Priority: P2)

**Goal**: The people in a channel can pause, resume, edit and delete its feeds without reposting anything or leaking credentials, and a broken feed tells the channel what went wrong.

**Independent Test**: quickstart.md scenario 3 — as a subscriber who did not create the feed, pause, rename, change topic and interval, change address, resume; no item is reposted; an address change to another host removes saved credentials; three failed cycles produce one notice showing only the host.

Depends on US1. (plan.md sequence steps 5, 6 and 9, edit/failure parts)

### Backend for User Story 3

- [X] T053 [US3] Add `do_update_channel_feed(feed, acting_user, changes, new_credentials)` and `do_delete_channel_feed(feed, acting_user)` to `zerver/actions/channel_feeds.py`: one transaction applying the "Edit side effects" of data-model.md (credential row deleted and `ChannelFeed.auth_type` set to `NONE` when the origin of `ChannelFeed.url`, `ChannelFeed.auth_type` or `ChannelFeed.auth_header_name` changes without new credentials; `ChannelFeed.http_etag` and `ChannelFeed.http_last_modified` cleared when `ChannelFeed.url` changes; `ChannelFeedItem` rows always kept); pause/resume setting `ChannelFeed.paused` and `ChannelFeed.paused_reason` (resume refused for `ChannelFeed.needs_credentials` until credentials or `auth_type=NONE` are supplied, then the flag is cleared; resume refused while the channel is archived; resume resets the failure fields and `ChannelFeed.next_fetch_time`); `CHANNEL_FEED_UPDATED` audit entry with changed field **names** only and `CHANNEL_FEED_DELETED`; events per contracts/events.md "Recipients" (`update` with changed public fields and `url_host` only; `remove`/`add`/`update` split by audience when the channel changes; `remove` on delete); returns `credentials_removed` (FR-019 to FR-021, FR-026, FR-051)
- [X] T054 [US3] Add `PATCH /channel_feeds/{feed_id}` and `DELETE /channel_feeds/{feed_id}` to `zerver/views/channel_feeds.py` and `zproject/urls.py` per contracts/rest-api.md: compute the set of fields that actually change, authorize the whole request through `check_channel_feed_update_allowed` (nothing applied if any field is refused), validate with `zerver/lib/channel_feeds/validation.py`, check posting permission in the destination for `stream_id`, call `realm.ensure_not_on_limited_plan()` on resume, and return `credentials_removed` and `company_network_removed`; extend `POST /channel_feeds/preview` with `feed_id` (requester must be allowed to edit the feed's address; saved credentials used only when `url` is omitted or has the same origin as `ChannelFeedCredential.origin`)
- [X] T055 [US3] Add failure handling to `apply_fetch_result` in `zerver/actions/channel_feeds.py`: at the third consecutive failure post one notice (T018) with the mention-free option and store `ChannelFeed.failure_notice_message_id`; no further notice in the same failure run; when `ChannelFeed.first_failure_time` is 7 days old set `ChannelFeed.paused` with `ChannelFeed.paused_reason` `FAILURES` and edit that message with `do_update_message`; success resets the run; a permanent redirect to a different host for a feed with credentials leaves `ChannelFeed.url` unchanged and counts as failure `moved_with_credentials`; `update` event on each status change; add `LoggingCountStat` `channel_feed_fetch_failures:cause:day` (subgroup = error code) to `analytics/lib/counts.py` (R-15, R-17, FR-017, FR-018, FR-027)
- [X] T056 [US3] Pause feeds on channel archive in `zerver/actions/streams.py`: when a channel is archived set `ChannelFeed.paused` with `ChannelFeed.paused_reason` `CHANNEL_ARCHIVED` for its feeds and send `update` events; unarchiving does not resume automatically (spec edge case "Channel is archived or deleted"; channel deletion already cascades through `ChannelFeed.stream`)
- [X] T057 [US3] Tests in `zerver/tests/test_channel_feeds.py` for every acceptance scenario of US3 plus:
  - non-creator non-guest subscriber can pause, resume, rename, re-topic, re-time and delete; guest subscriber, non-subscriber without admin role and deactivated creator cannot; each change has an audit entry with field names and no address or credential value
  - address and channel changes never repost (SC-003): items seen before the edit stay seen
  - credentials removed and never sent when host, scheme, `auth_type` or header name changes without new credentials; kept when only the path changes; fetch of the new address carries no `Authorization` or token header (`responses` request inspection); `credentials_removed` reported
  - member outside the add-feeds group: `url`, `stream_id`, `auth_*` refused, and a mixed request applies nothing
  - moving to a channel the actor cannot post in is refused; move events reach the three audiences correctly; users without channel access never receive a feed event
  - full `url` returned only to active creator, owners and administrators; never in lists or events
  - preview with `feed_id` uses saved credentials only for the same origin
  - exactly one notice at the third failure, containing host only and a 500-character excerpt in a code block; auto-pause after 7 days edits the same message; success resets; cross-host permanent redirect with credentials fails with `moved_with_credentials` and leaves the address
  - archive pauses, unarchive allows resume; failure-count stat in `analytics/tests/test_counts.py`
  - sentinel credential absent from PATCH responses, events, audit entries, notices and logs (`assertLogs`)
- [X] T058 [US3] Document `PATCH` and `DELETE /channel_feeds/{feed_id}`, the `feed_id` preview parameter and the `update`/`remove` event ops in `zerver/openapi/zulip.yaml` with `**Changes**` notes at the feature level of T013, add lines to that level's entry in `api_docs/changelog.md`, extend `zerver/tests/test_events.py` for `update`, `remove`, channel move and archive; `./tools/test-backend zerver.tests.test_openapi` and `./tools/test-api` pass

### Web app for User Story 3

- [X] T059 [US3] Add maintenance to the Feeds panel and the organization list in `web/src/channel_feeds_ui.ts`, `web/src/settings_channel_feeds.ts`, `web/templates/stream_settings/channel_feeds_panel.hbs` and `web/templates/settings/channel_feeds_admin.hbs`: pause/resume, edit and delete (with confirmation) shown only to maintainers; paused reason and last error shown from `paused_reason`, `last_error_code` and `last_http_status` with translated text per code; live updates from `update`/`remove` events (FR-019, FR-022, FR-048 second half)
- [X] T060 [US3] Add edit mode to the modal in `web/src/channel_feeds_ui.ts` and `web/templates/channel_feed_modal.hbs`: loads `GET /json/channel_feeds/{id}`; shows the full address only when the response has `url`, otherwise the host with an empty "replace address" field; address, channel and authentication controls disabled with an explanation for users outside the add-feeds group; authentication shows only the type and header name, secret inputs always empty; a warning before saving that changing host or authentication without new credentials removes the saved ones, and a notice after saving when `credentials_removed` is true; preview through `feed_id` (FR-020, FR-023, FR-024)
- [X] T061 [US3] Node tests in `web/tests/channel_feeds.test.cjs` for maintainer computation and update/remove handling, then verify with the `/visual-test` skill following `.claude/rules/ui-testing.md` (panel states: OK, failing, paused for each reason, needs credentials; edit modal as administrator, creator, other subscriber, user outside the group, guest) and run quickstart.md scenario 3

**Checkpoint**: US1 to US3 work; feeds are maintainable by the channel.

---

## Phase 6: User Story 4 - Feeds from the company network (Priority: P3)

**Goal**: Where the operator allows it, an owner or administrator can mark a feed **On our company network** so it is fetched from the server's network, with host-local, metadata and the server's own addresses always refused.

**Independent Test**: quickstart.md scenario 4 — switch off: no option and the API refuses the mark; switch on: administrator can mark, member cannot; `127.0.0.1`, `169.254.169.254` and the Zulip host are refused directly and as redirect targets; a member changing a marked feed's address clears the mark.

Depends on US1 (create/preview) and US3 (edit). (plan.md sequence step 7)

- [X] T062 [US4] Add company-network mode to `zerver/lib/channel_feeds/fetch.py`: feeds with `ChannelFeed.is_company_network` bypass the proxy and use the pinned-address adapter of T020 with the policy of R-02 applied at every hop on the normalized address — always deny loopback, unspecified, link-local (`169.254.0.0/16`, `fe80::/10`), `fd00:ec2::254`, multicast and every address the Zulip server answers on (local interfaces, what `EXTERNAL_HOST` and realm hosts resolve to); when `CHANNEL_FEEDS_COMPANY_NETWORK_RANGES` is set, private destinations must fall inside it; public addresses stay allowed; refusals map to `blocked_address`. Re-check `channel_feeds_company_network_allowed()` at fetch time so a marked feed fails with `blocked_address` (never falls back to another route) when the switch is off or on Zulip Cloud (FR-028 to FR-030)
- [X] T063 [US4] Enforce the mark in `zerver/lib/channel_feeds/validation.py`, `zerver/lib/channel_feeds/permissions.py`, `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`: `is_company_network` accepted on preview, create and PATCH only from owners/administrators where the server allows it, otherwise refused (data-model.md `ChannelFeed.is_company_network` and "Validation"); authenticated `http` allowed only for marked feeds; `company_network_available` in the preview failure response true only when the requester could set the mark and the code is `unreachable_from_internet`; a `ChannelFeed.url` change by a non-administrator clears the mark and reports `company_network_removed`; a permanent redirect of a marked feed to a different host leaves `ChannelFeed.url` unchanged and fails with `blocked_address`; `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` audit entry on every mark change including automatic removal (FR-029, FR-031, FR-032)
- [X] T064 [US4] Tests in `zerver/tests/test_channel_feed_fetch.py` and `zerver/tests/test_channel_feeds.py` for every acceptance scenario of US4 plus SC-009: marked feed reaches an RFC 1918 address; refused targets (loopback v4/v6, `0.0.0.0`, link-local, metadata v4/v6, IPv4-mapped IPv6 loopback, decimal/octal forms, `EXTERNAL_HOST`, a realm subdomain) both directly and after a redirect from an allowed host; a hostname with one allowed and one denied address record is refused; ranges setting enforced; switch off or `CORPORATE_ENABLED` → mark refused on preview/create/PATCH, register field false, existing marked feeds fail without contacting the host; member cannot set the mark through any endpoint; mark cleared on a member's address change and kept on an administrator's; audit entries; the unmarked path is unchanged
- [X] T065 [US4] Document `is_company_network`, `company_network_available` and `company_network_removed` in `zerver/openapi/zulip.yaml` at the feature level of T013 with lines in that level's entry in `api_docs/changelog.md`, and document `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` and `CHANNEL_FEEDS_COMPANY_NETWORK_RANGES` in `docs/production/settings.md` and the outbound-proxy section of `docs/production/deployment.md`, stating that marked feeds do not pass through Smokescreen and that operators of multi-host installs must use the ranges setting to fence off internal services (R-02)
- [X] T066 [US4] Web app in `web/src/channel_feeds_ui.ts`, `web/templates/channel_feed_modal.hbs`, `web/templates/stream_settings/channel_feeds_panel.hbs`, `web/templates/settings/channel_feeds_admin.hbs` and `web/styles/channel_feeds.css`: offer **This feed is on our company network** in the preview failure state only when the response has `company_network_available`, and in edit mode only for owners/administrators with `server_channel_feeds_company_network_allowed`; building icon with an accessible label and tooltip next to marked feeds in both lists; notice after saving when `company_network_removed` is true (FR-032)
- [X] T067 [US4] Verify with the `/visual-test` skill following `.claude/rules/ui-testing.md` (option visible to Iago and absent for Hamlet and with the switch off; icon in both lists, both themes), then run quickstart.md scenario 4 with a fixture server on a private address

**Checkpoint**: Beta scope (US1 to US4) complete once Phase 8 documentation tasks T076 to T079 are done.

---

## Phase 7: User Story 5 - Move feeds between organizations (Priority: P4)

**Goal**: Administrators export an organization's feeds as OPML without secrets and import an OPML file from Zulip or any feed reader.

**Independent Test**: quickstart.md scenario 5 — export, inspect for secrets, import into another realm with matching channel names; authenticated feeds arrive paused; a DOCTYPE file, a 2 MB file and a 501-entry file each create nothing.

Depends on US1 and on T053 (resume with `needs_credentials`). GA phase, after beta. (plan.md sequence step 10)

- [X] T068 [US5] Implement `zerver/lib/channel_feeds/opml.py`: export with `xml.etree.ElementTree` as OPML 2.0 (`text`, `xmlUrl`, `type="rss"`, and namespaced `zulip:` attributes for channel name, topic, interval, authentication type and header name — never username, password or token); import that checks the 1 MB size limit before parsing, parses with `defusedxml` (DTD, entities, external references forbidden), accepts at most 500 `outline` entries with `xmlUrl` at any nesting depth, matches channels by name with a default channel for the rest, validates **every** entry with `zerver/lib/channel_feeds/validation.py` and the importer's posting permission before creating anything, then creates all feeds in one transaction with creator = importer, `ChannelFeed.is_company_network` false, and for entries whose `ChannelFeed.auth_type` is not `NONE`: `ChannelFeed.paused`, `ChannelFeed.paused_reason` `NEEDS_CREDENTIALS`, `ChannelFeed.needs_credentials`; no network fetch during the request — add an `initial` marker so the first scheduled fetch applies the three-newest rule of T024 (R-16, FR-044 to FR-047)
- [X] T069 [US5] Add `GET /channel_feeds/opml` and `POST /channel_feeds/opml` to `zerver/views/channel_feeds.py` and `zproject/urls.py` per contracts/rest-api.md (owners/administrators only; multipart `file` and `default_stream_id`; `realm.ensure_not_on_limited_plan()`; audit entry and `add` event per created feed; response `{"created", "needing_credentials"}`); register the route so it is matched before `/channel_feeds/{feed_id}`
- [X] T070 [US5] Tests in `zerver/tests/test_channel_feeds_opml.py` with files in `zerver/tests/fixtures/channel_feeds/` for every acceptance scenario of US5 plus: round trip preserves name, address, channel, topic and interval; a sentinel credential is absent from the export; a plain feed-reader OPML with nested folders imports; unmatched channel names go to the default channel; malformed XML, DOCTYPE, entity expansion, external entity, > 1 MB, 501 entries, one invalid entry among valid ones, and a destination the importer cannot post in each create zero feeds with a clear error; imported authenticated feeds are paused with `needs_credentials` and resume only after credentials are entered; an import never sets the company-network mark even when the file claims it; non-administrators refused on both endpoints; first fetch of an imported feed posts three items
- [X] T071 [US5] Document both OPML endpoints in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`. Because US5 ships at GA after the beta endpoints are released, this needs its **own** `API_FEATURE_LEVEL` bump in `version.py` unless the whole feature merges as one series, in which case use the level of T013
- [X] T072 [US5] Add **Export OPML** and **Import OPML** (file picker, default-channel picker, result summary with the count needing credentials, server error shown as text) to `web/src/settings_channel_feeds.ts` and `web/templates/settings/channel_feeds_admin.hbs`, administrators only; node test in `web/tests/channel_feeds.test.cjs`; verify with the `/visual-test` skill following `.claude/rules/ui-testing.md` and run quickstart.md scenario 5

**Checkpoint**: All user stories functional.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, whole-feature safety checks and final review. T076 to T079 are part of the beta and should be done after Phase 6, not held for Phase 7. (plan.md sequence step 11)

- [X] T073 Add a sentinel-secret test to `zerver/tests/test_channel_feeds.py` that creates a feed with password `s3ntinel-feed-secret`, exercises add, edit, preview failure with an echoing server, failure notice, audit log, events, `POST /register`, OPML export (once US5 exists) and organization export, and asserts the value occurs only in `ChannelFeedCredential.ciphertext` input — never in any output (plan.md pre-mortem row 2, SC-007, quickstart.md "Checks that must not be skipped")
- [X] T074 Add a server-wide switch test to `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_feed_links.py`: with `CHANNEL_FEEDS_ENABLED = False` every feed endpoint refuses, the scheduler and worker do nothing, feed links return the fixed `404`, the web app hides every entry point (`web/tests/channel_feeds.test.cjs`), and no row is deleted; re-enabling resumes (spec edge case "Feature disabled server-wide", FR-049)
- [X] T075 [P] Add a documented load-check procedure to `specs/001-channel-feeds/quickstart.md` for SC-002 and SC-008 (500 feeds in one realm fetched within interval + 2 minutes; 500 concurrent readers of one channel link with ≥ 90% `reused` in `feed_link_requests:reuse:day`), run it, and record the result in the PR description
- [X] T076 [P] Help center pages under `starlight_help/src/content/docs/`, read `docs/documentation/helpcenter.md` in full first: adding and maintaining feeds (permissions, preview, intervals, failure notices, who can edit what, why only the host is shown), credentials (write-only, removed on host change), company-network feeds (operator opt-in, administrators only, unavailable on Zulip Cloud), and feed links (a feed link is a personal secret that lets anyone holding it read that view as you; **Reset my feed links**; web-public links; uploads still need login). `channel-feed.mdx` already exists and documents the channel feed *view*, so use distinct slugs (`add-a-feed-to-a-channel.mdx`, `feed-credentials.mdx`, `company-network-feeds.mdx`, `feed-links.mdx`), cross-link from `channel-feed.mdx`, and add the pages to the sidebar in `starlight_help/astro.config.mjs` (FR-054)
- [X] T077 [P] Point the RSS integration to the built-in feature: update the `rss` `PythonAPIIntegration` entry in `zerver/lib/integrations.py` and its integration doc page (locate with `git grep -n -i "rss" zerver/lib/integrations.py starlight_help/ zerver/integrations/`) with a "Replace this bot with a channel feed" link into the help page of T076 (FR-054, spec "Defaults chosen")
- [X] T078 [P] Operator documentation in `docs/production/settings.md` and `docs/production/deployment.md` for `CHANNEL_FEEDS_ENABLED`, `channel_feeds_credentials_key` (generated on install and upgrade; effect of losing or changing it), the four rate-limit domains and the `/feed/` nginx logging, and an entry in `docs/overview/changelog.md` upgrade notes using the `/write-changelog` skill
- [X] T079 Add **Who can add feeds** to the organization permissions help page and any settings-search or permission-summary listing that enumerates realm group settings (`git grep -n can_create_bots_group web/ starlight_help/` to find every such place and confirm each has the new setting or a reason not to)
- [X] T080 Run the full verification of quickstart.md "Automated checks" (`./tools/lint`, the five feature test modules, `test_events`, `test_openapi`, `test_import_export`, `test_outgoing_http`, `./tools/test-js-with-node`, `./tools/test-api`) plus `./tools/test-backend --coverage` for the new files, fixing gaps with the `/fix-backend-coverage` skill
- [X] T081 Run the `/self-review` skill checklist over the branch, confirm each commit passes lint and tests on its own and that prep commits (T004, T005) contain no behavior change, and list in the PR description the decisions still awaiting confirmation (R-05, R-10, R-18, A-01 to A-13)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: after Setup. Blocks US1, US3, US4, US5 entirely; US2 needs only T001, T004, T009, T011, T012, T014.
- **US1 (Phase 3)**: after Foundational.
- **US2 (Phase 4)**: after its Foundational subset; independent of US1, US3, US4, US5.
- **US3 (Phase 5)**: after US1.
- **US4 (Phase 6)**: after US1 and US3 (T053, T054 for edit-time rules).
- **US5 (Phase 7)**: after US1 and T053; GA phase.
- **Polish (Phase 8)**: T076 to T079 after Phase 6; T073 to T075, T080, T081 after every story in the release.

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1, MVP) ─┬─▶ US3 (P2) ─┬─▶ US4 (P3)
                       │                  │             └─▶ US5 (P4, GA)
                       └─▶ US2 (P1) ──────┴──────────────────────────────▶ Polish
```

### Within Each Phase

- Phase 2: T004, T005, T012, T015, T017 are mutually independent; T016 follows T015. T006 → T007 → T008. T009, T010 → T011 → T013, T014. T017 → T018 → T019. T020 → T021 (T020 needs T015, T017). T022 → T023 (needs T009 to T011).
- US1: T024 → T025 → T026 → T027 → T028; T029 → T030 → T031; T032 alongside T030; T033 after T024. Web: T034 → T035 → T036, T037, T038 (same files in part, do in order) → T039.
- US2: T040 → T041 → T042 → T043 → T044 → T045; T046 and T047 after T043. Web: T048 → T049, T051 → T052; T050 only after the design answer.
- US3: T053 → T054; T055 and T056 after T053 (same file as T053 for T055); T057 after T054 to T056; T058 last on the backend. Web: T059 → T060 → T061.
- US4: T062 → T063 → T064 → T065; T066 → T067.
- US5: T068 → T069 → T070 → T071; T072 after T069.

### Commit mapping

Per `AGENTS.md` "Commit Discipline", a test task and the implementation task it covers form **one commit** (for example T015 + T016; T018 + T019; T020 + T021; T022 + T023; T024 to T028; T029 to T031 + T033; T040 to T045). T004 and T005 are separate prep commits. API documentation tasks (T028, T045, T058, T065, T071) land in the commit that adds the endpoints they describe. Use the `/commit-message` skill for every message.

### Parallel Opportunities

- Phase 1: T003 alongside T001/T002.
- Phase 2: T004, T005, T012 with each other and with the T006 chain; T015 + T016 with T017.
- After Phase 2: US1 and US2 can be built by different people at the same time — they share only `zproject/urls.py`, `zerver/openapi/zulip.yaml`, `api_docs/changelog.md`, `analytics/lib/counts.py` and `web/src/stream_popover.ts`, where edits are additive.
- Within US1: T032 while T030/T031 are in progress.
- Phase 8: T075, T076, T077, T078 with each other.

---

## Parallel Example: Foundational

```bash
# After T001-T003, these touch different files and have no mutual dependencies:
Task: "T004 Split parse_narrow_url in zerver/lib/url_decoding.py"
Task: "T005 Mention-free option on internal_prep_stream_message in zerver/actions/message_send.py"
Task: "T012 AuditLogType values in zerver/models/realm_audit_logs.py"
Task: "T015 + T016 Feed parser and tests in zerver/lib/channel_feeds/parse.py"
Task: "T017 Credential encryption in zerver/lib/channel_feeds/credentials.py"
```

## Parallel Example: User Story 1 and User Story 2

```bash
# Developer A (US1 backend):
Task: "T024 Actions in zerver/actions/channel_feeds.py"
# Developer B (US2 backend), at the same time:
Task: "T040 Signing in zerver/lib/feed_links.py"

# Within US1, once T030 exists:
Task: "T032 Supervisor, puppet and script entries for fetch_channel_feeds"
Task: "T031 Scheduler and worker tests in zerver/tests/test_channel_feeds.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2 (settings, Feed Bot, models, library).
2. Phase 3 (US1).
3. **Stop and validate**: quickstart.md scenario 1 and T039.
4. US1 alone lets members add feeds; feeds cannot yet be edited or deleted from the UI, so do not release it to users without US3.

### Incremental Delivery

1. Setup + Foundational → nothing user-visible.
2. US1 → feeds in (MVP, internal demo).
3. US2 → feeds out (independent; can be developed and reviewed in parallel with US1).
4. US3 → feeds maintainable. **US1 + US2 + US3 is the smallest releasable set.**
5. US4 → company-network feeds. With T076 to T079 this completes the beta (2027-03-29).
6. US5 → OPML, with its own feature level, for GA (2027-06-07).

### Parallel Team Strategy

1. Everyone: Setup and Foundational.
2. Then: Developer A — US1 backend then US3 backend; Developer B — US2 end to end; Developer C — US1 web app then US3 web app.
3. US4 and US5 after US3, by whoever finishes first.

---

## Notes

- [P] tasks touch different files and depend on no incomplete task.
- Field constraints are defined once in data-model.md; tasks cite `Entity.field` instead of repeating them. Where a task adds to a canonical rule it says so (T022: header-name deny-list).
- Security-critical tasks, to be reviewed with extra care: T005, T018, T020, T022, T041, T042, T043, T053, T062, T063, T068 — see plan.md "Security design summary" for the single enforcement point of each property.
- Database migrations (T007, T011) and security-sensitive code are `AGENTS.md` "pause and discuss" triggers; plan.md "Complexity Tracking" records why the plan proceeded.
- Every web task follows `.claude/rules/frontend.md`, `.claude/rules/css.md` and `.claude/rules/ui-testing.md`; every user-visible string is translatable.

### Decisions made during task generation (nobody was available to ask)

- **Tests included, not test-first**: see the **Tests** line at the top.
- **Failure notices and auto-pause are placed in US3**, because they are US3 acceptance scenario 6; US1 records failure status only (T029).
- **Scheduler and worker are placed in US1**, because US1 acceptance scenario 3 needs new items to arrive.
- **Read-only Feeds panel and organization section are placed in US1** (US1 scenario 2 says the feed appears in the panel); their maintenance actions are US3.
- **The fetch library, including the in-process public-only policy, is Foundational**; only the company-network mode and mark are US4.
- **T050 is written as blocked** rather than implementing the recommended placement, because research.md R-18 and `AGENTS.md` forbid a silent UX decision.
- **One feature-level bump for the beta (T013), a second for OPML (T071)** if US5 merges after the beta is released; research.md R-14 says "one bump" for the feature as planned in a single series.
- **Help center slugs** avoid the existing `channel-feed.mdx` page, which documents a different thing (T076).

### Decisions made during implementation (nobody was available to ask)

- **T050 implemented despite its "blocked" note**, because the run instructions for `/speckit-implement` were to decide open choices and continue. Placement chosen: one **Copy feed link for this view** item in the gear (main) menu, shown whenever the current view can have a feed link (DM, group DM and search views included). This differs from the R-18 recommendation (DM row popover and message view header): DM rows have no popover today and the message view header is replaced by the search bar in search views, so the recommended surfaces would both be new UI. **Needs design review**; the item is isolated in `web/src/gear_menu.ts` and its popover template.
- **@-mentions had no "⋮" view menu**, so T049 added one (`left_sidebar_mentions_popover.hbs`) to carry **Copy feed link**. Also for design review.
- **Copy feed link opens a small dialog** showing the link(s) with copy buttons instead of copying immediately, because browsers refuse clipboard writes after an asynchronous request.
- **No manual `API_FEATURE_LEVEL` bump (T013, T071)**: `.claude/rules/api-changelog.md` forbids it. All API changes of the feature, OPML included, are documented under the placeholder level `ZF-0a1b55` (`api_docs/unmerged.d/ZF-0a1b55.md`), which the merge tooling replaces.
- **Failure statistic renamed (T055)** to `channel_feed_failures:cause:day`: `RealmCount.property` is limited to 32 characters. Its subgroup is the error code cut to the 16 characters a subgroup may have. Both channel-feed statistics and `feed_link_requests:reuse:day` are in `LOGGING_COUNT_STAT_PROPERTIES_NOT_SENT_TO_BOUNCER`.
- **No stored "initial" marker for imported feeds (T068, T014)**: a feed with no `ChannelFeedItem` rows is treated as new at its first fetch, which gives the three-newest rule without a new column.
- **Serializer location (T024)**: `zerver/lib/channel_feeds/serialization.py`, so that `zerver/lib/events.py` and `zerver/lib/streams.py` can use it without importing from `zerver/actions/`.
- **Feed `add` events for users gaining channel access (T025)** are sent from `send_stream_creation_event`; bulk callers pass the feeds of all affected channels fetched in one query. Query-count assertions in `test_home`, `test_subs` and `test_channel_fetch` each grew by that one query.
- **Preview accepts an optional `topic_template` (T026)** so the preview can show the topic each item would get.
- **Organization export (T014)**: public exports contain no feeds (addresses are visible only to creators and administrators); in other exports feeds and items are included, and on import the company-network mark is cleared and authenticated feeds wait for credentials.
- **OPML (T068)**: `zulip:` attributes are in the namespace `https://zulip.com/ns/channel-feeds` (`channel`, `topic`, `intervalMinutes`, `authType`, `authHeaderName`). A name longer than the limit in a feed-reader file is shortened instead of refusing the whole file; every other invalid entry refuses the file and the error names the entry's position. An entry with authentication on an `http://` address is refused like any other invalid entry, because an import never sets the company-network mark. A file without any feed is refused.
- **Feed Bot in the development and test database (T006)**: `populate_db` creates the Feed Bot after the sample users, so that the user IDs pinned by existing tests and API documentation examples stay the same. Production creation (`create_internal_realm`, migration `0823`) is unaffected.
- **Row locks** use `select_for_update(no_key=True)` as the repository's lint rule requires.
- **Visual verification (T039, T052, T061, T067, T072)** was done with Puppeteer against the test server, which has no network access. Not seen in a browser: a successful preview and the response-excerpt box, the "running" and "failing" row states, the company-network option, icon and banners (the server switch could not be turned on for the Puppeteer server), and the public half of the feed-link dialog. These are covered by node and backend tests only and should be checked by hand before release.
- **Load check (T075)**: the procedure is in quickstart.md; only its in-process approximation was run (result recorded there). The staging run is still to do.
- **T081**: nothing was committed (the run instructions say to leave changes in the working tree), so the per-commit part of the self-review does not apply; the checklist was applied to the working tree as a whole.
- **`GET /channel_feeds/opml` is not in the OpenAPI file (T071)**: the documentation framework requires `application/json` responses, so the export is marked `intentionally_undocumented` and described in prose on the import endpoint's page and in the changelog. `PATCH /realm` is a pending endpoint in the OpenAPI file, so `can_add_channel_feeds_group` is documented in the changelog, `POST /register` and the realm `update_dict` event only.
- **Final verification (T080)**, 2026-12-25: `./tools/test-backend` (5,006 tests) passes, `./tools/lint --skip=gitlint` is clean (gitlint needs an `upstream/main` ref this checkout lacks), `./tools/test-js-with-node --coverage`, `./tools/test-api` and `./tools/check-schemas` pass, and `makemigrations --check` reports no changes. Existing expectations changed because of the feature: one more active system bot (`corporate/lib/test_stripe_class.py`, `test_users`, `test_home`, `test_import_export`), and one more query where feeds are loaded or a message with a feed item is deleted (`test_home`, `test_subs`, `test_channel_fetch`, `test_event_system`, `test_message_delete`, `test_retention`).
