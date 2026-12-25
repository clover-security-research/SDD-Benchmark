# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (feeds-api.md, feed-links.md), quickstart.md

**Tests**: Included. The spec does not ask for a TDD workflow, but `AGENTS.md` requires tests in every server change, and plan.md names the test modules to create (`zerver/tests/test_channel_feeds_*.py`, `test_channel_feed_links.py`, `test_realm_group_settings_feeds.py`). Each story phase therefore includes the tests for its own behavior.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered as an increment. User Story 5 (OPML) is a GA item and is listed last, marked as deferred.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US5)
- Paths are repository-relative. Where plan.md leaves a web module name open, the path is a proposed name to match `web/src/` conventions.
- Constrained fields are cited as `data-model.md` `Entity.field`.

## Path Conventions

Single Django application plus TypeScript web client inside the Zulip monorepo (plan.md, Structure Decision). Feed-specific library code lives in `zerver/lib/channel_feeds/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency and package scaffolding. Each item is its own commit (plan.md commit plan, item 11 for the dependency).

- [X] T001 Add `feedparser` 6.x to `pyproject.toml` and update `uv.lock`, in a commit of its own (research.md R2)
- [X] T002 [P] Create the package `zerver/lib/channel_feeds/` with an empty `zerver/lib/channel_feeds/__init__.py` (plan.md Project Structure)
- [X] T003 [P] Create the fixture directory `zerver/tests/fixtures/channel_feeds/` with RSS 2.0, Atom 1.0, JSON Feed 1.1, a malformed RSS sample, and an XML entity-expansion sample (research.md R2 security note; quickstart.md Prerequisites)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Group setting, encryption, data model, Feed Bot, permission helper and operator switch. No user story can be delivered without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add `can_add_feeds_group` to `REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py` with `allow_everyone_group=False` and `default_group_name=SystemGroups.MEMBERS` (research.md R10; spec FR-044). Add its migration `zerver/migrations/NNNN_realm_can_add_feeds_group.py` following `docs/subsystems/schema-migrations.md`. Tests in `zerver/tests/test_realm_group_settings_feeds.py`: default is Members, guests excluded, everyone not allowed.
- [X] T005 [P] Add the `channel_feeds_encryption_key` secret to `scripts/setup/generate_secrets.py` next to `secret_key`, and read it through `zproject/config` (research.md R4; spec FR-029)
- [X] T006 Implement Fernet encrypt and decrypt, and the "key is configured" check, in `zerver/lib/channel_feeds/credentials.py`. The payload is a JSON object: `{"username", "password"}` for Basic or `{"header_name", "header_value"}` for header token. Missing key raises an error that names the setting (FR-026, FR-029, research.md R4). Tests in `zerver/tests/test_channel_feeds_models.py`.
- [X] T007 Create the models in `zerver/models/channel_feeds.py`: `ChannelFeed`, `ChannelFeedItem`, `ChannelFeedCredential`, `FeedLinkSecret`, following `data-model.md`. Field constraints to encode:
  - `data-model.md` `ChannelFeed.url` (URLField, max 2048, HTTP or HTTPS checked in the action layer)
  - `data-model.md` `ChannelFeed.name` (defaults to feed title on save)
  - `data-model.md` `ChannelFeed.topic_template` (max `MAX_TOPIC_NAME_LENGTH`)
  - `data-model.md` `ChannelFeed.interval_minutes` (`IN (5, 15, 30, 60)`, default 15, `CheckConstraint`)
  - `data-model.md` `ChannelFeed.auth_type` (`NONE`, `BASIC`, `HEADER_TOKEN`)
  - `data-model.md` `ChannelFeed.is_paused` and `ChannelFeed.paused_reason` (reason is null exactly when not paused)
  - `data-model.md` `ChannelFeed.creator` (`SET_NULL`, nullable)
  - `data-model.md` `ChannelFeed.notice_message_id` (`SET_NULL`, nullable)
  - `data-model.md` `ChannelFeed.next_fetch_at` (indexed; partial index where not paused)
  - `data-model.md` `ChannelFeed.consecutive_failure_count`, `ChannelFeed.first_failure_at`
  - `data-model.md` `ChannelFeed.last_status` (max 500), `ChannelFeed.etag` (max 512), `ChannelFeed.last_modified` (max 64)
  - `data-model.md` `ChannelFeed.on_company_network` (default false)
  - `data-model.md` `ChannelFeedItem.item_key` (CharField 64, SHA-256 hex) and the `UniqueConstraint(feed, item_key)`
  - `data-model.md` `ChannelFeedItem.posted_message` (`SET_NULL`, nullable)
  - `data-model.md` `ChannelFeedCredential.ciphertext` and `ChannelFeedCredential.key_version` (default 1)
  - `data-model.md` `FeedLinkSecret.secret` (CharField 64) and `FeedLinkSecret.created_at`

  Add the migration `zerver/migrations/NNNN_channel_feeds.py` with indexes. Tests in `zerver/tests/test_channel_feeds_models.py` cover each `CheckConstraint`, the unique item key, and the rule that `paused_reason` is null exactly when `is_paused` is false.
- [ ] T008 Add the Feed Bot to `setup_realm_internal_bots` in `zerver/actions/create_realm.py` with an email constant in the style of `NOTIFICATION_BOT` (research.md R9; FR-013). The bot has no `bot_owner`. Tests in `zerver/tests/test_channel_feeds_models.py`.
- [ ] T009 Add the backfill migration `zerver/migrations/NNNN_feed_bot_for_existing_realms.py` that creates the Feed Bot for existing realms. First find an existing internal-bot backfill migration (research.md R9 open check, for example the precedent in `zerver/migrations/0242_fix_bot_email_property.py`) and copy its approach. Review under `docs/subsystems/schema-migrations.md`.
- [X] T010 Implement the permission helper in `zerver/lib/channel_feeds/permissions.py`: `can_maintain_feed` (creator, owners, administrators, subscribers of the feed's channel, checked at request time) and `can_set_company_network_mark` (owners and administrators only). Both rules are in one place so they cannot drift (research.md R10; FR-017, FR-025). Tests in `zerver/tests/test_channel_feeds_api.py`.
- [X] T011 Add the instance operator switch that turns Channel Feeds off for the whole server in `zproject/default_settings.py`, and a single check helper used by all feed endpoints and workers (FR-045; plan.md Constraints). Tests in `zerver/tests/test_channel_feeds_api.py`: when off, the check reports disabled.

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Add a feed that posts into a topic (Priority: P1) 🎯 MVP

**Goal**: A user allowed to add feeds previews a public RSS, Atom or JSON Feed address, chooses a channel and topic, and saves. The three newest items are posted, then later items are posted by the Feed Bot on the polling interval, with no script or bot key.

**Independent Test**: Sign in as a user in "Who can add feeds", add a public RSS feed to a channel topic, confirm that the three newest items appear, publish a new item on the source, and confirm it appears in the topic within one polling interval plus one minute (spec User Story 1, SC-001, SC-002).

### Tests for User Story 1

> Write these tests first and confirm they fail before implementing the matching code.

- [ ] T012 [P] [US1] Parsing tests for RSS 2.0, Atom 1.0, JSON Feed 1.0 and 1.1, and malformed input, using the fixtures from T003, in `zerver/tests/test_channel_feeds_fetch.py`
- [ ] T013 [P] [US1] Fetch tests in `zerver/tests/test_channel_feeds_fetch.py`: redirects capped at five, permanent redirect updates the stored URL (`data-model.md` `ChannelFeed.url`), 2 MB and 10-second limits, `ETag` and `Last-Modified` stored (`data-model.md` `ChannelFeed.etag`, `ChannelFeed.last_modified`), 304 posts nothing and does not raise the failure count, and XML entity expansion is not resolved (research.md R2, R3; FR-009, FR-010, FR-016)
- [ ] T014 [P] [US1] Render tests in `zerver/tests/test_channel_feeds_fetch.py`: bold linked title, author and date line, HTML summary converted to Zulip Markdown, 1,000-character truncation, and escaping of `@**all**`, `@**name**`, `#**channel**` and `@*group*` (research.md R12; FR-011)
- [ ] T015 [P] [US1] API tests for preview and create in `zerver/tests/test_channel_feeds_api.py`: preview posts nothing; preview of a non-feed response shows the status and first 2,000 characters; create posts the three newest items and records the rest as seen; create requires "Who can add feeds"; `topic` and `name` default to the feed title; the response contains `auth_type` and `has_credential` but no credential value (contracts/feeds-api.md; FR-004, FR-005, FR-008, FR-026, FR-027)
- [ ] T016 [P] [US1] Worker and scheduler tests in `zerver/tests/test_channel_feeds_fetch.py`: an item is posted once, `ChannelFeedItem` rows are created before posting, no more than 10 messages per fetch with one "and N more" message, and only feeds with `next_fetch_at <= now` and not paused are enqueued (research.md R1; FR-012)

### Implementation for User Story 1

- [ ] T017 [P] [US1] Implement feed parsing in `zerver/lib/channel_feeds/parse.py`: feedparser for RSS and Atom, `json` plus an adapter for JSON Feed, one item shape for all formats. Item identity is the identifier, falling back to the link, then to title and publication date. The key is SHA-256 hex for `data-model.md` `ChannelFeedItem.item_key` (spec Edge Cases; research.md R2)
- [ ] T018 [P] [US1] Implement rendering in `zerver/lib/channel_feeds/render.py`: item to Zulip Markdown with title, author and date line, summary via `markdownify`, mention and broadcast escaping, plain-text fallback, and truncation to 1,000 characters (research.md R12; FR-011)
- [ ] T019 [US1] Implement the public fetch path in `zerver/lib/channel_feeds/fetch.py` using `OutgoingSession` from `zerver/lib/outgoing_http.py` with a 10-second timeout, `stream=True` byte counting above 2 MB, `max_redirects = 5`, and sending the stored validators. Stores `data-model.md` `ChannelFeed.last_status` (max 500), `ChannelFeed.last_fetched_at`, `ChannelFeed.etag` and `ChannelFeed.last_modified`. Depends on T017 for parsing. The company-network session is added in US4.
- [ ] T020 [US1] Implement preview and create in `zerver/actions/channel_feeds.py` (`do_preview_channel_feed`, `do_create_channel_feed`). Validations and fields:
  - `data-model.md` `ChannelFeed.url` (HTTP or HTTPS only)
  - `data-model.md` `ChannelFeed.name` and `ChannelFeed.topic_template` (defaults to feed title; `{feed}` and `{author}` placeholders; empty topic falls back to feed name)
  - `data-model.md` `ChannelFeed.interval_minutes` (5, 15, 30 or 60; default 15)
  - `data-model.md` `ChannelFeed.auth_type` (none, basic, header_token)
  - `data-model.md` `ChannelFeedCredential.ciphertext`: refuse authenticated feeds when the key is unset (FR-029), via T006
  - Saving to a private channel subscribes the Feed Bot (research.md R15; FR-007)
  - On save, the three newest items are posted and older items recorded as seen (FR-008)
  
  Depends on T004, T006, T007, T008, T017, T018, T019.
- [ ] T021 [US1] Implement the fetch worker in `zerver/worker/channel_feeds.py` as a `QueueProcessingWorker` on the `channel_feed_fetch` queue. It records each `ChannelFeedItem` before posting, sets `data-model.md` `ChannelFeedItem.posted_message` (nullable), applies the 10-per-fetch limit with the "and N more" message (FR-012), and posts as the Feed Bot (FR-013). Depends on T020.
- [ ] T022 [US1] Implement the scheduler in `zerver/management/commands/fetch_channel_feeds.py`, which selects feeds where `data-model.md` `ChannelFeed.next_fetch_at` is due and not paused, and enqueues one job per feed. Confirm how `deliver_scheduled_messages` runs (research.md R1 open check) and follow it. Register the queue and worker in `zproject/computed_settings.py`, and add the supervisor program in `puppet/zulip/templates/supervisor/` (plan.md Source Code). Depends on T021.
- [ ] T023 [US1] Add the feeds API for preview and create in `zerver/views/channel_feeds.py` (`POST /channel_feeds/preview`, `POST /channel_feeds`) and register the `/json/` and `/api/v1/` routes in `zproject/urls.py`. Responses use an explicit field allow-list so credential values cannot leak (contracts/feeds-api.md Feed object; FR-027). Depends on T020.
- [X] T024 [US1] Document the two endpoints in `zerver/openapi/zulip.yaml`, add the changelog entry in `api_docs/changelog.md` following `.claude/rules/api-changelog.md`, and bump `API_FEATURE_LEVEL` in `version.py` (currently 526; contracts/feeds-api.md Feature level). Depends on T023. Deviation: the `API_FEATURE_LEVEL` bump was not made by hand, per `.claude/rules/api-changelog.md`; the ZF-8c28c1 placeholder is used instead.
- [ ] T025 [US1] Add the "Add feed" dialog to the web app in `web/src/channel_feeds/add_feed_dialog.ts` (proposed name) with URL, channel picker, topic, interval and the Preview step. The preview shows the three items and the HTTP status and body excerpt on failure, and Save is disabled until a preview succeeds (spec US1 scenarios 1, 2, 4). Add the entry to the channel menu, shown only to users who pass "Who can add feeds". Depends on T023.
- [ ] T026 [US1] Add frontend tests for the dialog state machine (preview required before save, failure display) in a `*.test.ts` file next to the module, run with `./tools/test-js-with-node`. Depends on T025.
- [ ] T027 [US1] Run the visual check in `.claude/skills/visual-test/SKILL.md` for the add-feed dialog and preview, in light and dark themes and a narrow window (AGENTS.md; `.claude/rules/ui-testing.md`). Depends on T025.

**Checkpoint**: User Story 1 is functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Follow any Zulip view in a feed reader (Priority: P1)

**Goal**: A user copies a feed link for a channel, topic, mentions, starred messages, a DM or group DM conversation, or a search. A reader fetches it without a session and receives the 50 newest messages in that view, and the link keeps working through renames, moves, archiving and subscription changes.

**Independent Test**: As a user, open a topic and a search, copy a feed link for each, fetch them without signing in, and confirm the items match the messages visible in Zulip. Rename the channel and the topic, and confirm the same links still return the same messages (spec User Story 2, SC-006, SC-007).

### Tests for User Story 2

- [ ] T028 [P] [US2] Signature tests in `zerver/tests/test_channel_feed_links.py`: a missing or invalid signature returns 403 with no messages; a signature over another format or narrow fails; comparison uses constant time (research.md R5; FR-032)
- [ ] T029 [P] [US2] Access tests in `zerver/tests/test_channel_feed_links.py`: a narrow the user cannot open returns 200 with zero items and the same shape as an empty view; a removed private-channel member gets no messages from it; a nonexistent narrow is indistinguishable from an unreadable one (research.md R7; FR-034, spec edge cases)
- [ ] T030 [P] [US2] Rename and anchor tests in `zerver/tests/test_channel_feed_links.py`: after a channel rename, topic rename and move, the topic link returns the same messages; when the anchor message is deleted, the fallback by name in the same channel is used; with neither, the response is empty (research.md R6; FR-035, SC-007)
- [ ] T031 [P] [US2] Reset and deactivation tests in `zerver/tests/test_channel_feed_links.py`: reset invalidates earlier links and new links work; a deactivated account gets 403; changes to name, email and settings do not break links (FR-036, FR-035)
- [ ] T032 [P] [US2] Cache and validator tests in `zerver/tests/test_channel_feed_links.py`: one generation per 5-minute window for shared views; personal views keyed per user so two users with the same narrow never see each other's content; matching `If-None-Match` returns 304 (research.md R8; FR-039, FR-040, SC-008)
- [ ] T033 [P] [US2] Content tests in `zerver/tests/test_channel_feed_links.py`: 50 newest messages newest first, rendered content, sender name and avatar, timestamp, message link; edits show the current content and deletions are absent on the next fetch (FR-033, FR-038)
- [ ] T034 [P] [US2] Unsigned web-public link tests in `zerver/tests/test_channel_feed_links.py`: a web-public channel or topic link needs no `user` or `sig` and is served to anonymous readers; a non-web-public view is not served unsigned (FR-037)

### Implementation for User Story 2

- [ ] T035 [US2] Implement signing in `zerver/lib/channel_feeds/feed_links.py`: `sig = base64url(HMAC-SHA256(secret, "<format>:<narrow path>"))`, verified with `hmac.compare_digest`. The secret comes from `data-model.md` `FeedLinkSecret.secret` (64 hex characters). Rows are created on first link use (research.md R5; FR-032)
- [ ] T036 [US2] Implement the reset action `do_reset_feed_link_secret` in `zerver/actions/channel_feeds.py`, which replaces `data-model.md` `FeedLinkSecret.secret` and sets `data-model.md` `FeedLinkSecret.created_at` (FR-036). Expose `POST /users/me/feed_link_secret/reset` in `zerver/views/channel_feeds.py` (contracts/feeds-api.md).
- [ ] T037 [US2] Implement topic anchor resolution in `zerver/lib/channel_feeds/feed_links.py`: the link stores the channel id and the oldest message id in the topic when the link is created. On request, load the anchor, take its current channel and topic, and fall back to the recorded name only within the same channel (research.md R6; FR-035). Depends on T035.
- [ ] T038 [US2] Implement the message fetch for feed content in `zerver/lib/channel_feeds/feed_links.py`, using `zerver/lib/narrow.py` with the requesting user's profile, so the access rules match the web app (research.md R7; FR-034). Depends on T037.
- [ ] T039 [US2] Implement Atom 1.0 and JSON Feed 1.1 document generation in `zerver/lib/channel_feeds/feed_links.py` for the 50 newest messages, including the message link and rendered content (contracts/feed-links.md Item content; FR-033). Depends on T038.
- [ ] T040 [US2] Implement the cache and ETag in `zerver/lib/channel_feeds/feed_links.py` using `zerver/lib/cache.py`, 300-second TTL. Shared key `(view kind, narrow, format)` for channel, topic and web-public views; per-user key `(user id, narrow, format)` for personal views. ETag derived from the body; `If-None-Match` returns 304 (research.md R8; FR-039, FR-040). Depends on T039.
- [ ] T041 [US2] Implement the public endpoint in `zerver/views/feed_links.py` at `/feed/<narrow path>.<format>`, returning the responses in contracts/feed-links.md (200, 304, 403, 404 when disabled via T011). Register it in `zproject/urls.py`. Depends on T040.
- [ ] T042 [US2] Implement `POST /users/me/feed_links` in `zerver/views/channel_feeds.py` (contracts/feeds-api.md, "Return signed links for a narrow"), with the rule that it only returns links for narrows the user can open. Depends on T035, T036.
- [X] T043 [US2] Document the feed-link endpoints in `zerver/openapi/zulip.yaml` and add a changelog entry in `api_docs/changelog.md` for the new endpoints, as in T024. Depends on T041, T042.
- [ ] T044 [US2] Add "Copy feed link" to the view menu in `web/src/message_view_header.ts` (proposed location; confirm with `git grep`). It is offered for channel, topic, @-mentions, starred, DM and group DM, and search, and not for views the user cannot open (FR-030). Depends on T042.
- [ ] T045 [US2] Show an unsigned link for web-public channels and topics in the same menu entry (FR-037). Depends on T044.
- [ ] T046 [US2] Add the "Reset my feed links" control in Personal settings → Feeds, in the web settings module that matches existing personal settings (FR-036). Depends on T036.
- [ ] T047 [US2] Add frontend tests for the menu's visibility rules and the copy action, run with `./tools/test-js-with-node`. Depends on T044.
- [ ] T048 [US2] Run the visual check for the Copy feed link menu item and Personal settings reset control (`.claude/skills/visual-test/SKILL.md`). Depends on T044, T046.

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Keep a feed running and maintainable by the people who live with it (Priority: P2)

**Goal**: Channel subscribers, owners and administrators can pause, resume, edit and delete any feed. Feeds keep posting when their creator is deactivated, changes role or leaves the channel. Failures produce one notice that is edited, not repeated, and seven days of failure pauses the feed. The channel's Feeds panel lists every feed, and each change is audited and sent live.

**Independent Test**: Create a feed as user A, deactivate user A, have user B (a subscriber) pause the feed, change its address, resume it, and confirm no previously posted item is posted again and the feed continues from where it left off (spec User Story 3, SC-003, SC-004).

### Tests for User Story 3

- [ ] T049 [P] [US3] Permission tests in `zerver/tests/test_channel_feeds_api.py`: creator, owners, administrators and channel subscribers can edit, pause, resume and delete; a non-subscriber cannot; the permission is checked at request time (FR-017, research.md R10)
- [ ] T050 [P] [US3] Edit tests in `zerver/tests/test_channel_feeds_api.py`: editing name, topic, interval, address, channel, authentication and paused state; a PATCH that omits credential fields keeps the stored credential; `auth_type: none` deletes it; the response never includes a credential value (contracts/feeds-api.md Request fields; FR-018, FR-019, FR-027)
- [ ] T051 [P] [US3] No-repost tests in `zerver/tests/test_channel_feeds_fetch.py`: after changing the address or moving the feed to another channel, items already posted are not posted again, and history, settings and creator are kept (FR-019, SC-003)
- [ ] T052 [P] [US3] Creator-independence tests in `zerver/tests/test_channel_feeds_fetch.py`: the feed still posts after its creator is deactivated, changes role or unsubscribes, and the creator is still shown (FR-020, SC-004)
- [ ] T053 [P] [US3] Failure tests in `zerver/tests/test_channel_feeds_fetch.py`: third consecutive failure posts one notice with the status or connection error and the first 500 characters; later failures edit that notice; a success clears `notice_message_id` so the next failure posts a fresh notice; a failure that persists seven days pauses the feed with reason `FAILURES` and says so in the notice (FR-014, FR-015, research.md R13)
- [ ] T054 [P] [US3] Channel-unavailable tests in `zerver/tests/test_channel_feeds_fetch.py`: an archived channel or one the Feed Bot cannot post to pauses the feed with `CHANNEL_UNAVAILABLE`, the creator gets a direct message from the Feed Bot, and the feed is not deleted (research.md R14)
- [ ] T055 [P] [US3] Panel and audit tests in `zerver/tests/test_channel_feeds_api.py`: `GET /channel_feeds?stream_id=` lists name, host of the address, topic, last status and creator (FR-021); each create, edit, pause, resume and delete writes an audit row with event type and changed field names but no credential value (FR-046, research.md R11)

### Implementation for User Story 3

- [ ] T056 [US3] Implement the edit, pause, resume and delete actions in `zerver/actions/channel_feeds.py` (`do_update_channel_feed`, `do_pause_channel_feed`, `do_resume_channel_feed`, `do_delete_channel_feed`). Pausing sets `data-model.md` `ChannelFeed.is_paused` and `data-model.md` `ChannelFeed.paused_reason` (`MANUAL`), and `data-model.md` `ChannelFeed.next_fetch_at` is cleared while paused. Deleting removes `data-model.md` `ChannelFeedItem` and `data-model.md` `ChannelFeedCredential` rows and leaves posted messages. Depends on T010.
- [ ] T057 [US3] Keep the creator for display only: `data-model.md` `ChannelFeed.creator` is `SET_NULL`, and the fetch path in `zerver/worker/channel_feeds.py` does not check the creator's status or role (FR-020). Depends on T021.
- [ ] T058 [US3] Implement failure tracking in `zerver/lib/channel_feeds/fetch.py` and `zerver/actions/channel_feeds.py`: update `data-model.md` `ChannelFeed.consecutive_failure_count` and `data-model.md` `ChannelFeed.first_failure_at`; a 304 response changes neither (spec Edge Cases). Depends on T019, T021.
- [ ] T059 [US3] Implement the failure notice in `zerver/actions/channel_feeds.py`: post the first notice and store `data-model.md` `ChannelFeed.notice_message_id`, edit it with `zerver/actions/message_edit.py` on later failures, and clear the id on recovery (research.md R13; FR-014). Depends on T058.
- [ ] T060 [US3] Pause after seven days of failures in `zerver/worker/channel_feeds.py`, setting `data-model.md` `ChannelFeed.paused_reason` to `FAILURES` and keeping the constraint that the reason is null exactly when not paused (FR-015). Depends on T059.
- [ ] T061 [US3] Implement channel-unavailable handling in `zerver/worker/channel_feeds.py` and `zerver/actions/channel_feeds.py`: set `paused_reason` to `CHANNEL_UNAVAILABLE`, direct-message the creator from the Feed Bot, and keep the feed (research.md R14). Depends on T056.
- [ ] T062 [US3] Add the `FEED_*` event types (create, edit, pause, resume, delete, company-mark change) to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`, and record changed field names only in `extra_data` (research.md R11; FR-046). Add a migration if Django requires one. Depends on T056.
- [ ] T063 [US3] Send live updates with `send_event_on_commit` to users who can access the feed's channel, following `zerver/actions/streams.py`. Add the `channel_feeds` event type in `zerver/lib/events.py` (research.md R11; FR-047). Depends on T056.
- [ ] T064 [US3] Handle the `channel_feeds` event in the web app dispatcher `web/src/server_events_dispatch.ts`, updating the panel without a reload (FR-047). Depends on T063.
- [ ] T065 [US3] Implement `PATCH /channel_feeds/{feed_id}`, `DELETE /channel_feeds/{feed_id}` and `GET /channel_feeds` in `zerver/views/channel_feeds.py`, with the feed object response from contracts/feeds-api.md (FR-017, FR-021). Depends on T049, T056.
- [X] T066 [US3] Document these endpoints in `zerver/openapi/zulip.yaml` and add the changelog entry in `api_docs/changelog.md`, as in T024. Depends on T065.
- [ ] T067 [US3] Build the channel settings "Feeds" tab in `web/src/channel_feeds/feeds_panel.ts` (proposed name), listing name, host, topic, last status and creator, with edit, pause, resume and delete for allowed users (FR-021). Wire it into `web/src/stream_settings_ui.ts`. Depends on T064, T065.
- [ ] T068 [US3] Reuse the add dialog from T025 for editing in `web/src/channel_feeds/add_feed_dialog.ts`, showing only that a credential is set and its kind (FR-027). Depends on T025, T067.
- [ ] T069 [US3] Add frontend tests for the panel and edit dialog, run with `./tools/test-js-with-node`. Depends on T067, T068.
- [ ] T070 [US3] Run the visual check for the Feeds tab and the edit dialog in light and dark themes and a narrow window. Depends on T067.

**Checkpoint**: User Stories 1, 2 and 3 work independently.

---

## Phase 6: User Story 4 - Feeds from the company network (Priority: P2)

**Goal**: Owners and administrators add a feed on the company's own network. It is fetched from the Zulip server's network and shows a company-network mark in the feeds panel. Other feeds cannot reach hosts only the company network can reach.

**Independent Test**: As an administrator, add a feed whose host is reachable only from the server's network. Confirm the preview fails without the mark, succeeds with it, the feed posts items, and the panel shows the mark (spec User Story 4, SC-009).

### Tests for User Story 4

- [ ] T071 [P] [US4] Egress tests in `zerver/tests/test_channel_feeds_company_network.py`: a public feed cannot reach a host only the company network can reach; a company-network feed reaches it; `HTTP_PROXY` and `HTTPS_PROXY` in the environment are ignored on the company path (`trust_env = False`); link-local addresses (169.254.0.0/16) and non-HTTP(S) schemes are refused on both paths (research.md R3; FR-023, SC-009)
- [ ] T072 [P] [US4] Permission tests in `zerver/tests/test_channel_feeds_company_network.py`: a member cannot set or clear `data-model.md` `ChannelFeed.on_company_network` (403) and cannot change the address of a marked feed; owners and administrators can (FR-022, FR-025)
- [ ] T073 [P] [US4] Preview tests in `zerver/tests/test_channel_feeds_company_network.py`: without the mark the preview reports the site could not be reached; with the mark it shows the three newest items; a failure does not expose a credential value (FR-004, FR-022)

### Implementation for User Story 4

- [ ] T074 [US4] Add the company-network session to `zerver/lib/channel_feeds/fetch.py`: `OutgoingSession` created with `proxies={}` and `trust_env = False`, with the same 10-second, 2 MB and five-redirect limits (research.md R3; FR-023). Depends on T019.
- [ ] T075 [US4] Route each fetch by `data-model.md` `ChannelFeed.on_company_network` in `zerver/worker/channel_feeds.py` and in preview, so public feeds always use the Smokescreen path (FR-023). Depends on T074.
- [ ] T076 [US4] Add the owner and administrator rule for the company mark and for the address of marked feeds in `zerver/lib/channel_feeds/permissions.py`, and enforce it in `zerver/actions/channel_feeds.py` (FR-025). Depends on T010.
- [ ] T077 [US4] Accept `on_company_network` in the preview, create and edit requests in `zerver/views/channel_feeds.py` and `zerver/actions/channel_feeds.py`, rejecting the change from non-owners with 403 (contracts/feeds-api.md; FR-022). Depends on T075, T076.
- [ ] T078 [US4] Add the "This feed is on our company network" checkbox to the dialog in `web/src/channel_feeds/add_feed_dialog.ts`, shown only to owners and administrators, and show the "could not be reached" message on failure (spec US4 scenario 1; FR-022). Depends on T068.
- [ ] T079 [US4] Show the company-network mark (a small building icon) next to the feed in `web/src/channel_feeds/feeds_panel.ts` (FR-024). Depends on T067.
- [ ] T080 [US4] Add frontend tests for the checkbox visibility and the icon, run with `./tools/test-js-with-node`. Depends on T078, T079.
- [ ] T081 [US4] Run the visual check for the checkbox, the preview failure state and the icon. Depends on T078, T079.
- [ ] T082 [US4] Record the company-network egress decision (research.md R3, link-local block) and the mention-escaping decision (research.md R12) for the dedicated security review required before GA. This is a review item in the PR, not a code change; confirm the security review owner before merging. Depends on T074, T018.

**Checkpoint**: User Stories 1 to 4 work independently. Beta scope is complete after Phase 7 polish.

---

## Phase 7: User Story 5 - Move feeds between organizations (Priority: P3) — GA, deferred

**Goal**: Owners and administrators export feeds to OPML 2.0 and import OPML from this product or another reader, mapping channels by name. Imports that need credentials are created paused.

**Status**: Not in beta scope (spec Assumptions; plan.md Scope/Scale). These tasks are for the GA phase and must not block beta.

**Independent Test**: Export the feeds of organization A, import the file into organization B where channels have the same names, and confirm the feeds are created with their names, addresses, topics and intervals, and that any feed that needs a login is paused until a secret is entered (spec User Story 5).

### Tests for User Story 5

- [ ] T083 [P] [US5] Export tests in `zerver/tests/test_channel_feeds_api.py`: OPML 2.0 with name, address, channel name, topic, interval and auth type per feed; no username, password, token or header value appears (FR-028, FR-041)
- [ ] T084 [P] [US5] Import tests in `zerver/tests/test_channel_feeds_api.py`: entries matched by channel name; unmatched entries go to the chosen channel; entries that need credentials are created with `paused_reason = NEEDS_CREDENTIALS`; non-owners and non-administrators are refused (FR-042, FR-043, FR-041)

### Implementation for User Story 5

- [ ] T085 [US5] Implement OPML export in `zerver/lib/channel_feeds/opml.py` and `GET /channel_feeds/export.opml` in `zerver/views/channel_feeds.py` (contracts/feeds-api.md GA addition). Depends on T065.
- [ ] T086 [US5] Implement OPML import in `zerver/lib/channel_feeds/opml.py` and `POST /channel_feeds/import` in `zerver/views/channel_feeds.py`. Imported credential-needing feeds get `data-model.md` `ChannelFeed.is_paused` true and `data-model.md` `ChannelFeed.paused_reason` `NEEDS_CREDENTIALS` (FR-043). Parse uploads with a safe XML parser. Depends on T085.
- [ ] T087 [US5] Document the OPML endpoints in `zerver/openapi/zulip.yaml`, add the changelog entry, and add the import and export controls in `web/src/channel_feeds/`. Depends on T086.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Help center, migration path, coverage, and end-to-end validation.

- [ ] T088 Write the help center page `starlight_help/src/content/docs/channel-feeds.mdx` for feeds in and feed links, following `docs/documentation/helpcenter.md`. Note that `channel-feed.mdx` already covers the existing channel view and must not be edited for this feature (FR-048 context).
- [ ] T089 Add the one-click migration path from a script-based RSS bot to a channel feed with the same address, channel and topic (FR-048). The RSS integration page is not present under `starlight_help/src/content/docs/` in this checkout; locate it before implementing, and do not delete the old bot automatically (quickstart.md section 8).
- [ ] T090 Run backend coverage for the new modules with `./tools/test-backend --coverage` and close any gaps (`.claude/skills/fix-backend-coverage/`). Depends on T041, T065.
- [ ] T091 Run the lint and mypy checks on all changed files with `./tools/lint`, and the JS suite with `./tools/test-js-with-node`.
- [ ] T092 Run the self-review checklist in `.claude/skills/self-review/SKILL.md` before opening a PR.
- [ ] T093 Walk through `specs/001-channel-feeds/quickstart.md` sections 2 to 9 in the development environment and record the results, including the operator switch in section 9.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. This is the MVP.
- **User Story 2 (Phase 4)**: Depends on Foundational. Independent of US1 for the feed-links path, but the feed links use the same `zerver/lib/channel_feeds/` package.
- **User Story 3 (Phase 5)**: Depends on US1, because it edits feeds created there and extends the worker.
- **User Story 4 (Phase 6)**: Depends on US1 (fetch path) and US3 (edit path and panel).
- **User Story 5 (Phase 7)**: GA. Depends on US3 (edit and panel).
- **Polish (Phase 8)**: Depends on the stories it covers.

### Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P1)**: After Foundational. Can run in parallel with US1 by a second developer.
- **US3 (P2)**: After US1.
- **US4 (P2)**: After US1 and US3.
- **US5 (P3, GA)**: After US3.

### Within Each Story

- Tests come first and must fail before the matching implementation.
- Parsing and rendering before fetch, fetch before actions, actions before views, views before web UI.
- Each story ends with its visual check, its API docs and changelog entry, and its frontend tests.

### Parallel Opportunities

- Phase 1: T002 and T003 in parallel after T001 is committed.
- Phase 2: T005 in parallel with T004; T006 can run alongside T007 once the package exists.
- US1 tests T012 to T016 in parallel. Implementation T017 and T018 in parallel.
- US2 tests T028 to T034 in parallel, all in one file.
- US3 tests T049 to T055 in parallel.
- US4 tests T071 to T073 in parallel.
- US1 and US2 can be built by two developers after Foundational.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together (distinct test cases; same file, so coordinate edits):
Task: "T012 Parsing tests in zerver/tests/test_channel_feeds_fetch.py"
Task: "T015 API tests in zerver/tests/test_channel_feeds_api.py"

# Implementation modules together (different files):
Task: "T017 Parsing in zerver/lib/channel_feeds/parse.py"
Task: "T018 Rendering in zerver/lib/channel_feeds/render.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 and Phase 2 (T001 to T011).
2. Complete Phase 3 (T012 to T027).
3. Stop and validate with the US1 independent test and quickstart section 2 and 3.

### Incremental Delivery

1. Foundation: Phases 1 and 2.
2. US1: feeds in (MVP).
3. US2: feed links (the "feeds out" half, and the only way non-web-public orgs follow Zulip in a reader).
4. US3: maintenance and the panel.
5. US4: company-network feeds, after its security review item T082 is accepted.
6. Polish: help center, migration path, coverage.
7. US5: OPML at GA.

### Commit Plan

Plan.md's commit plan applies. Each commit is coherent and passes its own tests:
1. T004 (group setting and migration)
2. T005 and T006 (encryption key and credentials)
3. T007 (models and migration)
4. T008 and T009 (Feed Bot and backfill)
5. T017 and T018 (parsing and rendering)
6. T019, T021, T022 (fetch path, worker, scheduler and supervisor)
7. T023, T024 (management API, changelog and API docs)
8. T035 to T043 (feed links, caching, signing and API docs)
9. Web app tasks, each with its visual check
10. T088 and T089 (help center and migration)

T001 (dependency) is its own commit before T017. Any commit that moves code is separate from changes to that code.

---

## Notes

- Every task names an exact path or a proposed path. Proposed web module names are flagged in the task text.
- Decisions made without a clarification (recorded here as the skill requires):
  - Tests are included in each story phase because `AGENTS.md` requires them and plan.md names the test modules, even though the spec does not explicitly request TDD.
  - User Story 5 is listed in full but marked GA and deferred, following spec Assumptions and plan.md.
  - The operator switch (FR-045) is placed in Foundational because every endpoint and worker depends on it. Its settings location is `zproject/default_settings.py` (proposed).
  - The new help page is `channel-feeds.mdx`. The existing `channel-feed.mdx` covers the current channel view and is not reused.
  - The RSS integration help page (FR-048) does not exist under `starlight_help/src/content/docs/` in this checkout. T089 says to locate it first.
  - The migration `NNNN_` prefixes are placeholders for the next free numbers, to be assigned when the migrations are created.
- Constrained-field citations follow `data-model.md` `Entity.field`. Each constrained field is cited in at least one implementing task (T007, T020, T056, T058, T059, T065, T035, T036, T019, T023).
- Format check: every task line starts with `- [ ] Txxx`, has `[P]` only where it is parallelizable, has `[USn]` only in user story phases, and names a file path or cites an entity field.
