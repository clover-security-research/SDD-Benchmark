---

description: "Task list for Channel Feeds"

---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not request tests explicitly, but AGENTS.md requires tests for every server change ("All server changes must include nice tests"), and plan.md lists the test modules per commit. Each test task is written before the implementation it covers. See Notes, item 1.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Phase 2 must complete before any story phase starts.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US10), from spec.md
- Every task names the exact file path it changes
- Constrained fields are cited as `data-model.md` `Entity.field`; the citation is the canonical definition, so the constraint is not restated here

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, settings and secret that later phases read

- [X] T001 Add `feedparser` 6.x to `pyproject.toml` and update `uv.lock`, in a commit of its own (plan.md commit 1; research.md Decision 1). REVIEW: maintainer confirms the dependency before merge. _Not committed, per the instruction to leave changes in the working tree._
- [X] T002 [P] Add `FEED_BOT = "feed-bot@zulip.com"` and `CHANNEL_FEEDS_ENABLED = False` to `zproject/default_settings.py` beside `NOTIFICATION_BOT` (research.md Decisions 8 and 11; FR-42). The default is off; see Notes, item 2.
- [X] T003 [P] Read `channel_feeds_credential_key` through `get_secret` in `zproject/computed_settings.py`, as an optional secret, so an unset key blocks only authenticated feeds (research.md Decision 4; FR-30).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, realm setting, audit event types, migrations and permission helpers that every user story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create `zerver/models/channel_feeds.py` with `ChannelFeed`, `ChannelFeedItem` and `FeedLinkSecret`, following `data-model.md` Entities. Cite each constrained field: `data-model.md` `ChannelFeed.name` (max length 100), `ChannelFeed.url` (2048, http/https), `ChannelFeed.topic_template` (60, `{feed}` and `{author}` only), `ChannelFeed.interval_minutes` (choices 5, 15, 30, 60), `ChannelFeed.auth_type` (choices none, basic, header_token), `ChannelFeed.encrypted_credentials`, `ChannelFeed.needs_secret`, `ChannelFeed.on_company_network`, `ChannelFeed.creator` (`SET_NULL`), `ChannelFeed.is_paused`, `ChannelFeed.next_fetch_at` (indexed; null while paused), `ChannelFeed.last_fetch_result`, `ChannelFeed.consecutive_failure_count`, `ChannelFeed.first_failure_at`, `ChannelFeed.failure_notice_message`, `ChannelFeed.http_etag` (512), `ChannelFeed.http_last_modified` (128). Add the indexes named in `data-model.md` Constraints and indexes. Add `data-model.md` `ChannelFeedItem.item_key_hash` (64 hex characters) with `UniqueConstraint(channel_feed, item_key_hash)` (FR-18), and `data-model.md` `ChannelFeedItem.message` (`SET_NULL`). Add `data-model.md` `FeedLinkSecret.user_profile` (primary key) and `FeedLinkSecret.secret` (32 bytes).
- [X] T005 Add the `can_add_feeds_group` `GroupPermissionSetting` to `Realm` in `zerver/models/realms.py`, beside `can_create_bots_group`. Use the defaults in `data-model.md` Realm settings additions: members by default, `allow_everyone_group=False`, guests excluded (FR-9).
- [X] T006 Add `RealmAuditLog` event types for feed create, update, pause, resume, delete and company-network mark change in `zerver/models/realm_audit_logs.py` (research.md Decision 12; FR-22, FR-26). Extra data holds changed field names and the feed id, never values.
- [X] T007 Expand migration `zerver/migrations/0819_channel_feeds.py`: create the three new tables and a nullable `can_add_feeds_group` column. No data changes (research.md Decision 10; `docs/subsystems/schema-migrations.md`). REVIEW: maintainer confirms the migration before merge (AGENTS.md).
- [X] T008 Create the Feed Bot. Add a backfill helper and migration `zerver/migrations/0820_create_feed_bot_for_realms.py` for existing realms, and create the bot for new realms beside notification bot creation (locate with `git grep 'NOTIFICATION_BOT' zerver/actions zerver/lib`). Senders resolve through `get_system_bot(settings.FEED_BOT, realm_id)` (research.md Decisions 8 and 10; FR-16). _Deviation: the Feed Bot is a realm-internal bot in REALM_INTERNAL_BOTS; existing realms are backfilled by the existing create_realm_internal_bots command, and migration 0820 sets the group default instead. See research.md._
- [X] T009 Conditional: create `zerver/migrations/0821_channel_feeds_constraints.py` only if `can_add_feeds_group` needs a non-null constraint after the backfill (research.md Decision 10). If it is not needed, do not create the file and say so in the commit message. REVIEW: maintainer confirms.
- [X] T010 Create `zerver/lib/channel_feeds/__init__.py` and `zerver/lib/channel_feeds/permissions.py` with: `is_channel_feeds_enabled()` (FR-42); `is_realm_plan_allowed(realm)` (FR-44; research.md Decision 11; REVIEW: plan mapping is a product decision); `can_add_feeds(user_profile)` checking `can_add_feeds_group` (FR-9); `can_manage_channel_feed(user_profile, feed)` for creator, administrators and channel subscribers (FR-19; `data-model.md` Access rules); `can_set_company_network_mark(user_profile)` for owners and administrators only (FR-23). Checks run in the action layer, not only in views (`data-model.md` Validation rules).

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Add a feed that posts into a channel topic (Priority: P1) 🎯 MVP

**Goal**: A member in `can_add_feeds_group` previews and saves an RSS, Atom or JSON Feed address; the Feed Bot posts its newest items and later items on each poll.

**Independent Test**: As a member in `can_add_feeds_group`, add a public feed address to a channel, preview it, save it, and confirm that the three newest items appear in the chosen topic and that a new item published later appears after its polling interval.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T011 [P] [US1] Write parser tests in `zerver/tests/test_channel_feeds_parsers.py`: RSS 2.0, Atom 1.0 and JSON Feed 1.0/1.1 fixtures; an item without `guid` or `id` falls back to its link (FR-2); an item with neither identifier yields no `ChannelFeedItem` and counts as failed; a document containing `<!ENTITY` is rejected before parsing (research.md Decision 1).
- [X] T012 [P] [US1] Write fetch tests in `zerver/tests/test_channel_feeds_fetch.py`: the public route is used by default (FR-24); a 10 s timeout and a body over 2 MB are failed fetches (FR-48); more than 5 redirects fail (FR-11); validators from the previous response are sent, and a 304 response yields no items (FR-10).
- [X] T013 [P] [US1] Write posting tests in `zerver/tests/test_channel_feeds_posting.py`: saving posts the 3 newest items and records every other current item as seen (FR-8); the sender is the Feed Bot (FR-16); a fetch posts at most 10 items and then one "and N more" message (FR-13); a repeated item key is never posted again (FR-18); saving into a private channel subscribes the Feed Bot (FR-7).
- [X] T014 [US1] Write API tests in `zerver/tests/test_channel_feeds_api.py` for preview and create: a member outside `can_add_feeds_group` is refused, and guests are refused by default (FR-9); preview posts nothing (FR-5); with `CHANNEL_FEEDS_ENABLED` off the endpoints return 404 (FR-42); an invalid scheme, interval or topic placeholder is refused (`data-model.md` `ChannelFeed.url`, `ChannelFeed.interval_minutes`, `ChannelFeed.topic_template`); a channel the caller cannot see is refused.
- [X] T015 [US1] Write poller tests in `zerver/tests/test_channel_feeds_posting.py`: a due feed is enqueued once; overlapping runs skip the same row (`select_for_update(skip_locked=True)`); a new item posts after its interval (SC-002).

### Implementation for User Story 1

- [X] T016 [P] [US1] Create `zerver/lib/channel_feeds/parsers.py`: `feedparser` for RSS and Atom; a small JSON Feed 1.0/1.1 parser on the `json` module; a DTD entity guard run before any parsing; returns each item's identifier, link, title, author and summary (FR-1, FR-2; research.md Decision 1).
- [X] T017 [US1] Create `zerver/lib/channel_feeds/fetch.py` with `ChannelFeedPublicSession(OutgoingSession)`, role `channel_feed`, routed through Smokescreen (`zerver/lib/outgoing_http.py`). It enforces a 10 s timeout, a 2 MB body cap and at most 5 redirects, and sends the validators stored in `data-model.md` `ChannelFeed.http_etag` and `ChannelFeed.http_last_modified` (FR-10, FR-11, FR-48).
- [X] T018 [P] [US1] Create `zerver/lib/channel_feeds/items.py`: the item key is the SHA-256 hex of the identifier or the link, matching `data-model.md` `ChannelFeedItem.item_key_hash`; the message is a bold linked title, an author and date line, and the summary converted to Zulip Markdown and truncated at 1,000 characters (FR-12).
- [X] T019 [US1] Create `zerver/actions/channel_feeds.py` with `do_create_channel_feed` and `do_post_feed_items`. Each posted item writes its `ChannelFeedItem` row and sends its message in one transaction (plan.md pre-mortem). Items recorded as seen without posting keep `ChannelFeedItem.message` null. Subscribe the Feed Bot when the target `ChannelFeed.stream` is private (FR-7). Sender is `get_system_bot(settings.FEED_BOT, realm_id)`.
- [X] T020 [US1] Create `zerver/views/channel_feeds.py` with `POST /json/channel_feeds/preview`: fetches with the entered settings and returns the title, format and the 3 newest items as messages, posting nothing (FR-5; `contracts/feeds-api.md` Preview). Use `typed_endpoint` validators and gate with `can_add_feeds`.
- [X] T021 [US1] Add `POST /json/channel_feeds` to `zerver/views/channel_feeds.py`. The name defaults to the feed title (FR-3; `data-model.md` `ChannelFeed.name`, max 100). The topic defaults to the feed title and may use `{feed}` and `{author}` (FR-4; `data-model.md` `ChannelFeed.topic_template`). The interval defaults to 15 minutes (FR-3; `data-model.md` `ChannelFeed.interval_minutes`). `stream_id` must be visible to the caller. Calls `do_create_channel_feed`.
- [X] T022 [US1] Register the `/json/channel_feeds/preview` and `/json/channel_feeds` routes in `zproject/urls.py`.
- [X] T023 [US1] Create `zerver/management/commands/poll_channel_feeds.py`: selects due feeds (`data-model.md` `ChannelFeed.next_fetch_at` at or before now, `ChannelFeed.is_paused` false) in batches with `select_for_update(skip_locked=True)`, advances `next_fetch_at` when it enqueues, and enqueues one `channel_feed_fetch` event per feed (research.md Decision 2).
- [X] T024 [US1] Add a `channel_feed_fetch` handler to `zerver/worker/deferred_work.py`: fetch with validators, parse, skip recorded item keys, post new items with `do_post_feed_items`, and store `ChannelFeed.last_fetch_at` and `ChannelFeed.last_fetch_result`.
- [X] T025 [US1] Add a supervisor entry that runs `poll_channel_feeds` every minute in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, and a log file rotation entry in `puppet/zulip/templates/logrotate/zulip.template.erb` (research.md Decision 2). _Deviation: runs from cron through zulip::cron in app_frontend_once.pp, not supervisor, because the poller is one-shot. Puppet was not run here._
- [X] T026 [US1] Document preview and create in `zerver/openapi/zulip.yaml`, with changelog entries per `.claude/rules/api-changelog.md`, in the same commit as T020 and T021.
- [ ] T027 [US1] Add the **Who can add feeds** group setting to organization settings for owners and administrators, rendered through `web/src/group_permission_settings.ts` the same way as `can_create_bots_group` (FR-9, FR-43). Visual test. _Implemented; visual test not run._
- [X] T028 [P] [US1] Add the Feeds panel shell with an **Add feed** button in channel settings: `web/src/channel_feeds_panel.ts` and templates in `web/templates/channel_feeds/`. The server passes `CHANNEL_FEEDS_ENABLED` and whether the user can add feeds through page params, and the button shows only when both are true (FR-9, FR-42).
- [X] T029 [US1] Add `web/src/channel_feeds_form.ts` with name, address, channel, topic and interval fields, a Preview button that renders messages exactly as they will post (FR-5, FR-12), and a Save button that calls the create endpoint.
- [X] T030 [P] [US1] Write node tests in `web/tests/channel_feeds_form.test.ts` for any pure logic extracted from the form, such as the default name and topic from the feed title.
- [ ] T031 [US1] Visual test of the add form and the Feeds panel with the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`) and `.claude/rules/ui-testing.md`: light and dark themes, narrow widths. _Not done: visual test not run (no dev server)._

**Checkpoint**: User Story 1 is fully functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Read any Zulip view in a feed reader (Priority: P1)

**Goal**: Every openable view offers **Copy feed link**; the signed `/feed/...` URL returns the 50 newest messages for that view and is cached and conditional.

**Independent Test**: Copy a feed link for a topic and for the user's @-mentions view, open each in a feed reader, then rename the channel and unsubscribe from it; both links still load.

**Open point**: FR-34 requires links to survive topic renames. Zulip topic narrows are name-based, so a renamed topic cannot be followed by name. See Notes, item 3, and decide it before T036 and T037 are implemented.

### Tests for User Story 2 ⚠️

- [X] T032 [P] [US2] Write feed-link tests in `zerver/tests/test_channel_feed_links.py`: valid signature returns 200 (FR-32); wrong or missing signature returns 403 (FR-33); a deactivated user returns 403 (FR-33); reset invalidates old links (FR-35); web-public views need no signature (FR-37); a non-public view without a signature returns 403 (FR-37); the response holds the 50 newest messages, newest first (FR-36); messages from channels the user cannot access are absent (FR-38); edits update entries and deletions remove them (FR-36); a link signed for one format is refused for the other; an empty view is a valid empty feed; a matching `If-None-Match` returns 304 (FR-47).

### Implementation for User Story 2

- [X] T033 [P] [US2] Create `zerver/lib/channel_feeds/feed_links.py`: canonical string `<format>\n<realm_id>\n<narrow path>\n<user_id>` (`contracts/feed-links.md`); HMAC-SHA256 with `data-model.md` `FeedLinkSecret.secret` (32 bytes from `secrets.token_bytes`), encoded as URL-safe base64; comparison with `hmac.compare_digest` (FR-33); get-or-create `FeedLinkSecret` on the first copy (`data-model.md` FeedLinkSecret Rules).
- [X] T034 [P] [US2] Create `zerver/lib/channel_feeds/feed_documents.py`: resolves the canonical narrow path to narrow terms, fetches the 50 newest messages with `fetch_messages` in `zerver/lib/narrow.py` with `access_narrow` enforcing visibility (FR-38), and renders Atom 1.0 or JSON Feed 1.1 (FR-36; `contracts/feed-links.md` Document content).
- [X] T035 [US2] Create `zerver/views/feed_links.py` with `GET /feed/<narrow path>.atom` and `.json`, taking `user` and `sig` parameters. Responses follow `contracts/feed-links.md`: 200, 304, 403 or 404. The ETag is derived from the newest message id, the newest `last_edit_time` and the format (FR-47). Refused when `CHANNEL_FEEDS_ENABLED` is off (FR-42). Register the routes in `zproject/urls.py`.
- [X] T036 [US2] Cache rendered bodies for 300 s with `cache_with_key` (`zerver/lib/cache.py`). The key is realm, canonical narrow and format, and adds `user_profile_id` for every view that is not web-public (research.md Decision 6; FR-38, FR-46, SC-007).
- [X] T037 [US2] Add `GET /json/users/me/feed_link` in `zerver/views/feed_links.py`. It takes a narrow and returns a signed link for the atom and json formats, or an unsigned link for web-public views (FR-31, FR-32, FR-37). This endpoint is not in `contracts/feeds-api.md`; add it there and in `zerver/openapi/zulip.yaml`, with changelog entries (Notes, item 4).
- [X] T038 [US2] Create `zerver/actions/feed_links.py` with `do_reset_feed_link_secret`: deletes and recreates the caller's `FeedLinkSecret` row (FR-35; `data-model.md` FeedLinkSecret Rules).
- [X] T039 [US2] Add `POST /json/users/me/feed_links/reset` in `zerver/views/users.py`, calling `do_reset_feed_link_secret` and returning one new link for the current view (`contracts/feed-links.md` Reset). Register the route in `zproject/urls.py` and document it in `zerver/openapi/zulip.yaml` with a changelog entry.
- [X] T040 [P] [US2] Add `web/src/feed_link.ts`: a **Copy feed link** action for channel, topic, @-mentions, starred, DM and group DM, and search views. It is offered only for views the user can open (FR-31), and it uses the link from T037.
- [X] T041 [P] [US2] Add `web/src/settings_feed_links.ts` for **Reset my feed links** in personal settings. After the reset it offers a new link for the current view (FR-35).
- [X] T042 [P] [US2] Write node tests in `web/tests/feed_link.test.ts` for link building: narrow to path, format suffix, and no signature for web-public views.
- [ ] T043 [US2] Visual test of the Copy feed link menu entries and the reset control in personal settings with the `visual-test` skill, in light and dark themes. _Not done: visual test not run (no dev server)._

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Keep a feed running when people change (Priority: P1)

**Goal**: Feeds keep running when their creator is deactivated or leaves, and any channel member can pause, edit, resume or delete them without reposting items.

**Independent Test**: Create a feed as user A, deactivate user A, and confirm it still posts. Then, as a channel member who did not create it, pause it, change its topic, resume it, and confirm no posted item is reposted.

### Tests for User Story 3 ⚠️

- [X] T044 [P] [US3] Write permission and continuity tests in `zerver/tests/test_channel_feeds_permissions.py`: the feed keeps posting after its creator is deactivated, changes role or unsubscribes (SC-003, FR-17); a channel subscriber can pause, edit and delete a feed they did not create (FR-19); a non-subscriber is refused; an administrator is allowed.

### Implementation for User Story 3

- [X] T045 [US3] Add `PATCH /json/channel_feeds/<feed_id>` and `DELETE /json/channel_feeds/<feed_id>` to `zerver/views/channel_feeds.py`. Actions `do_update_channel_feed`, `do_pause_channel_feed`, `do_resume_channel_feed` and `do_delete_channel_feed` in `zerver/actions/channel_feeds.py` enforce `can_manage_channel_feed` (FR-19). Editing keeps the feed id, history, settings and creator (FR-20). Deleting leaves posted messages in place (US3-6).
- [X] T046 [US3] Make pause and resume follow `data-model.md` State transitions. Pausing sets `ChannelFeed.is_paused` and clears `ChannelFeed.next_fetch_at`. Resuming sets `next_fetch_at` and clears the pause. Items published during the pause post on resume, within the per-fetch limit (spec edge case).
- [X] T047 [US3] Skip feeds whose `ChannelFeed.stream` is archived in `zerver/management/commands/poll_channel_feeds.py`, and resume them when the channel is unarchived (`data-model.md` Channel archived).
- [X] T048 [US3] Add tests to `zerver/tests/test_channel_feeds_posting.py`: no item is posted again after an address change, a channel move, a pause or a resume (FR-18; US3-4).
- [X] T049 [US3] Write audit log entries for create, update (changed field names only), pause, resume and delete, using the event types from T006 (FR-22). Test in `zerver/tests/test_channel_feeds_api.py`.
- [ ] T050 [US3] Add edit controls to `web/src/channel_feeds_form.ts` for name, address, channel, topic, interval and paused state, and pause, resume and delete controls to `web/src/channel_feeds_panel.ts`, shown to users who can manage the feed (FR-19, FR-20). Visual test. _Implemented; visual test not run._

**Checkpoint**: User Stories 1, 2 and 3 all work independently.

---

## Phase 6: User Story 4 - Subscribe to intranet feeds (Priority: P2)

**Goal**: Owners and administrators mark a feed as on the company network, and it is fetched through the company-network route with the same limits.

**Independent Test**: As an administrator, add a feed on a host reachable only from the server's network. Confirm that preview fails without the mark, succeeds with it, and that the feed then posts on schedule.

### Tests for User Story 4 ⚠️

- [X] T051 [P] [US4] Write company-network tests in `zerver/tests/test_channel_feeds_fetch.py`: the company-network session is used only when `ChannelFeed.on_company_network` is set (FR-24); it sends no proxy and ignores environment proxies; it keeps the same 10 s timeout and 2 MB cap; a non-owner or non-administrator cannot set the mark in preview, create or PATCH (FR-23); each mark change is audited (FR-26).

### Implementation for User Story 4

- [X] T052 [US4] Add `ChannelFeedCompanyNetworkSession` to `zerver/lib/channel_feeds/fetch.py`: role `channel_feed_company_network`, `proxies={}`, `trust_env=False`, same 10 s timeout and 2 MB cap (FR-24; research.md Decision 3). REVIEW: security-sensitive; maintainer approves before merge (spec Assumptions).
- [X] T053 [US4] Choose the session from `ChannelFeed.on_company_network` in `zerver/lib/channel_feeds/fetch.py`, for both the poller fetch and preview (FR-24).
- [X] T054 [US4] Accept `on_company_network` in preview, create and PATCH in `zerver/views/channel_feeds.py`. Enforce `can_set_company_network_mark` in `zerver/actions/channel_feeds.py` (FR-23) and write the company-network audit event (FR-26). Document the field in `zerver/openapi/zulip.yaml`.
- [ ] T055 [US4] In `web/src/channel_feeds_form.ts`, show the company-network option only to owners and administrators, and offer it after a preview connection failure (US4-1; FR-23). Visual test. _Implemented; visual test not run._
- [ ] T056 [US4] Show a building icon in `web/src/channel_feeds_panel.ts` for each feed with `ChannelFeed.on_company_network` set (FR-25). Visual test in light and dark themes. _Implemented; visual test not run._

**Checkpoint**: User Stories 1 to 4 work independently.

---

## Phase 7: User Story 5 - Keep feed credentials secret (Priority: P2)

**Goal**: Usernames, passwords and header tokens are stored encrypted, decrypted only for a fetch, and never shown again.

**Independent Test**: Add a feed with Basic authentication, save it, then inspect the edit form, the panel, API responses and exports. Confirm the secret appears nowhere, and that a new secret, once entered, is used on the next fetch.

### Tests for User Story 5 ⚠️

- [X] T057 [P] [US5] Write credential tests in `zerver/tests/test_channel_feed_credentials.py`: the stored value is ciphertext, not plaintext (FR-27); decryption happens only inside a fetch request (FR-29); saving an authenticated feed is refused with a clear message when the key is unset, and unauthenticated feeds still save (FR-30); no response, list, export or audit entry contains a secret value (FR-22, FR-28, SC-006); a new secret entered through PATCH is used on the next fetch (US5-2).

### Implementation for User Story 5

- [X] T058 [US5] Create `zerver/lib/channel_feeds/credentials.py`: `nacl.secret.SecretBox` encryption and decryption keyed by the secret from T003, with a version prefix in the ciphertext so a later rotation can add a key (research.md Decision 4). Store the result in `data-model.md` `ChannelFeed.encrypted_credentials`. REVIEW: security-sensitive; maintainer approves before merge.
- [X] T059 [US5] In `zerver/lib/channel_feeds/fetch.py`, apply Basic and header-token credentials to the request only, for the duration of the fetch (FR-29). A decryption failure, such as a lost key, becomes a failed fetch with a clear message (plan.md pre-mortem). `data-model.md` `ChannelFeed.auth_type` defines the allowed values.
- [X] T060 [US5] Accept `auth_type`, `username`, `password`, `header_name` and `header_value` on preview, create and PATCH in `zerver/views/channel_feeds.py`. Refuse an authenticated `ChannelFeed.auth_type` when the key is unset (FR-30; `data-model.md` Validation rules). Representations return only `has_secret` (`contracts/feeds-api.md`).
- [ ] T061 [US5] In `web/src/channel_feeds_form.ts`, show a secret field as "secret is set" with no value. Changing it requires entering a new value (FR-28). Visual test. _Implemented; visual test not run._

**Checkpoint**: User Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Understand and repair a failing feed (Priority: P2)

**Goal**: After three consecutive failures the Feed Bot posts one notice in the topic; after seven days of failure the feed is paused and the notice is updated.

**Independent Test**: Point a feed at an address that returns HTTP 500. Confirm that after three failed fetches one notice appears with the status and the start of the body, that no further notice appears, and that after a simulated seven days the feed is paused and the notice updated.

### Tests for User Story 6 ⚠️

- [X] T062 [P] [US6] Write failure tests in `zerver/tests/test_channel_feeds_posting.py`: the third consecutive failure posts exactly one notice with the status or connection error and the first 500 characters of the body (FR-14); later failures post nothing more; after seven days the feed is paused and the notice is edited (FR-15); a success resets the count and clears the notice reference (US6-4); an item with no identifier counts as a failed item.

### Implementation for User Story 6

- [X] T063 [US6] In `zerver/actions/channel_feeds.py`, add `do_record_channel_feed_failure` and `do_record_channel_feed_success`. They update `ChannelFeed.consecutive_failure_count`, `ChannelFeed.first_failure_at`, `ChannelFeed.last_fetch_result` and `ChannelFeed.last_fetch_error`, and post the notice once, recording it in `ChannelFeed.failure_notice_message` (`data-model.md`).
- [X] T064 [US6] Build the notice text in `zerver/lib/channel_feeds/items.py`: the HTTP status or connection error, then the first 500 characters of the response body (FR-14).
- [X] T065 [US6] When a failure streak reaches seven days, pause the feed (`ChannelFeed.is_paused`) and edit the existing notice to say so (FR-15), in `zerver/actions/channel_feeds.py`, called from the `channel_feed_fetch` handler in `zerver/worker/deferred_work.py`.

**Checkpoint**: User Stories 1 to 6 work independently.

---

## Phase 9: User Story 7 - Preview and fix a feed address that the site does not serve as a feed (Priority: P2)

**Goal**: A preview that fails shows the HTTP status and the start of the response body; permanent redirects update the stored address.

**Independent Test**: Preview an address that returns an HTML login page. Confirm the preview shows the status and the first 2,000 characters, and that nothing is saved.

### Tests for User Story 7 ⚠️

- [X] T066 [P] [US7] Write tests in `zerver/tests/test_channel_feeds_api.py` and `zerver/tests/test_channel_feeds_fetch.py`: a non-feed response returns `result: error` with the HTTP status and the first 2,000 characters (FR-6); a connection error returns `http_status: null`; preview saves nothing; a permanent redirect updates `ChannelFeed.url` (FR-11); more than 5 redirects fail.

### Implementation for User Story 7

- [X] T067 [US7] Return the preview error shape from `zerver/views/channel_feeds.py` and `zerver/lib/channel_feeds/fetch.py`, as in `contracts/feeds-api.md` (FR-6).
- [X] T068 [US7] On a permanent redirect, save the new location to `data-model.md` `ChannelFeed.url` through `zerver/actions/channel_feeds.py`, validated as http or https (FR-11).
- [ ] T069 [US7] In `web/src/channel_feeds_form.ts`, show the status and body excerpt after a failed preview. A Save after a failed preview asks the person to confirm first (spec edge case). Visual test. _Implemented; visual test not run._

**Checkpoint**: User Stories 1 to 7 work independently.

---

## Phase 10: User Story 8 - Find and manage feeds in a channel (Priority: P2)

**Goal**: The channel's Feeds panel lists every feed posting into it, and administrators can list all feeds.

**Independent Test**: Create two feeds in one channel and one in another. Open the first channel's panel and confirm exactly the two feeds are listed, with the listed fields.

### Tests for User Story 8 ⚠️

- [X] T070 [P] [US8] Write list tests in `zerver/tests/test_channel_feeds_api.py`: a channel with two feeds lists exactly those two, with name, URL host, topic, last fetch status and creator (US8-1); feeds in a channel the caller cannot access are hidden (US8-2); an administrator without `stream_id` sees all feeds; the full URL is absent from list responses.

### Implementation for User Story 8

- [X] T071 [US8] Add `GET /json/channel_feeds` to `zerver/views/channel_feeds.py`, with an optional `stream_id` and a channel access check. Representation follows `contracts/feeds-api.md`: `url_host` only, `has_secret`, and never any secret value.
- [ ] T072 [US8] List each feed in `web/src/channel_feeds_panel.ts` with name, address host, topic, last fetch status and creator (FR-21). Visual test. _Implemented; visual test not run._

**Checkpoint**: User Stories 1 to 8 work independently.

---

## Phase 11: User Story 9 - Move feeds between organizations (Priority: P3, GA scope)

**Goal**: Owners and administrators export feeds to OPML 2.0 without secrets, and import OPML from this product or another reader.

**Independent Test**: Export an organization with three feeds. Import the file into a second organization where two channel names match and one does not. Confirm the matched feeds land in their channels, the unmatched one lands in the chosen channel, and all three keep their addresses, intervals and topics.

**Scope**: GA, not beta (spec Assumptions; plan.md commit 20).

### Tests for User Story 9 ⚠️

- [X] T073 [P] [US9] Write OPML tests in `zerver/tests/test_channel_feeds_opml.py`: export holds name, address, channel name, topic, interval and authentication type, and no secret (FR-39); import matches channels by name with a fallback channel (FR-40); an authenticated feed imports paused with `data-model.md` `ChannelFeed.needs_secret` set and is listed in the summary (FR-41); entries without a usable address are skipped and listed (US9-4); parsing uses `defusedxml`.

### Implementation for User Story 9

- [X] T074 [US9] Create `zerver/lib/channel_feeds/opml.py`: an OPML 2.0 writer and a parser built on `defusedxml` (research.md Decision 13).
- [X] T075 [US9] Add `GET /json/channel_feeds/export` and `POST /json/channel_feeds/import` to `zerver/views/channel_feeds.py`, for owners and administrators (FR-39, FR-40). Document them in `zerver/openapi/zulip.yaml` with changelog entries.
- [ ] T076 [US9] Add import and export controls for owners and administrators in a new `web/src/channel_feeds_import_export.ts`, linked from organization settings (FR-43). Visual test. _Not done: the web import and export page is not implemented; the server endpoints are (T075)._

---

## Phase 12: User Story 10 - Migrate from the zulip_rss bot (Priority: P3)

**Goal**: The RSS integration help page offers a one-click action that replaces an active `zulip_rss` bot with a channel feed for each of its feeds.

**Independent Test**: In an organization with an active RSS bot, open the RSS integration page and confirm the migration action is offered. Use it and confirm the feed has the bot's address and channel, and no already-posted item is reposted.

- [ ] T077 [US10] Locate the source of the RSS integration help page. Research.md says `git grep` did not find it, and plan.md suggests `zerver/lib/integrations.py` as the likely source. Record the path in the commit message. If no source is found, stop this phase and report it to the user; T080 cannot proceed without it. _Blocked: the RSS help page source is integrations/rss/doc.md in the external python-zulip-api package, not in this repository. See research.md._

### Tests for User Story 10 ⚠️

- [ ] T078 [P] [US10] Write tests in `zerver/tests/test_channel_feeds_api.py`: with an active `zulip_rss` bot, the migration action is offered (US10-1); using it creates a feed with the bot's address and channel (US10-2); the items the bot has already posted are recorded as seen and not posted (Notes, item 5). _Not done: blocked with T079._

### Implementation for User Story 10

- [ ] T079 [US10] Add `do_replace_zulip_rss_bot_with_feeds` to `zerver/actions/channel_feeds.py` and expose it through an endpoint in `zerver/views/channel_feeds.py`. It creates a feed for each bot feed and seeds the current items as seen without posting (Notes, item 5). _Blocked: the server cannot read the zulip_rss bot's feed addresses, which live in the bot's own config. See research.md._
- [ ] T080 [US10] Add the migration action to the RSS integration help page source found in T077, shown to administrators and linked to the T079 endpoint (FR-45; US10-1). Depends on T077. _Blocked on T077._

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Help center, validation and release checks

- [X] T081 [P] Write the help center article `starlight_help/src/content/docs/channel-feeds.mdx` covering add, manage, failures, company network and credentials, following `docs/documentation/helpcenter.md`.
- [X] T082 [P] Write the help center article `starlight_help/src/content/docs/feed-links.mdx` covering copy, reset, web-public views and the topic-rename limit decided under Notes, item 3, following `docs/documentation/helpcenter.md`.
- [X] T083 Add a sweep test in `zerver/tests/test_channel_feeds_api.py`: with `CHANNEL_FEEDS_ENABLED` off, every feed endpoint and feed-link route returns 404 and the UI entry points are absent (FR-42).
- [X] T084 Run `./tools/lint` on the changed files and `./tools/test-backend zerver.tests.test_channel_feeds_parsers zerver.tests.test_channel_feeds_fetch zerver.tests.test_channel_feeds_api zerver.tests.test_channel_feeds_posting zerver.tests.test_channel_feeds_permissions zerver.tests.test_channel_feed_links zerver.tests.test_channel_feed_credentials`. Fix coverage gaps with the `fix-backend-coverage` skill.
- [ ] T085 Run `./tools/test-js-with-node`, then complete the visual-test checklist for every UI change. _Node tests pass; visual-test checklist not run._
- [ ] T086 Run the six scenarios in `specs/001-channel-feeds/quickstart.md` and record the results. _Not run: needs a running dev server._
- [X] T087 Run the `/self-review` checklist before opening a PR. Prefix the title with `[ai]` and write the description with `/pr-description`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories.
- **User Stories (Phases 3 to 12)**: Depend on Foundational. US1 and US2 can run in parallel. US3 depends on US1 (feeds must exist). US4, US5, US6 and US7 extend US1's fetch and preview code. US8 extends the panel shell from T028. US9 and US10 depend on US1 and US3.
- **Polish (Phase N)**: Depends on all desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: No story dependencies. Builds the MVP.
- **US2 (P1)**: Independent of US1 apart from the shared permission helpers in T010.
- **US3 (P1)**: Depends on US1.
- **US4 (P2)**: Depends on US1 (fetch and preview) and US8 (the icon in T056 needs the panel).
- **US5 (P2)**: Depends on US1 (preview and create).
- **US6 (P2)**: Depends on US1 (fetch handler).
- **US7 (P2)**: Depends on US1 (preview).
- **US8 (P2)**: Depends on the panel shell from US1.
- **US9 (P3, GA)**: Depends on US1 and US3.
- **US10 (P3)**: Depends on US1 and US3, and on T077.

### Within Each User Story

- Tests are written first and fail before implementation.
- Models before actions; actions before views; views before web UI.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Setup: T002 and T003 run in parallel.
- Foundational: T004 to T006 touch different files and can run in parallel.
- US1: T011, T012 and T013 (tests) run in parallel; T016 and T018 run in parallel.
- US2: T032, T033 and T034 run in parallel; T040, T041 and T042 run in parallel.
- Different stories can be worked on in parallel after Phase 2 if staffed.

---

## Parallel Example: User Story 1

```bash
# Write the three test modules together:
Task: "T011 Write parser tests in zerver/tests/test_channel_feeds_parsers.py"
Task: "T012 Write fetch tests in zerver/tests/test_channel_feeds_fetch.py"
Task: "T013 Write posting tests in zerver/tests/test_channel_feeds_posting.py"

# Build the independent helpers together:
Task: "T016 Create zerver/lib/channel_feeds/parsers.py"
Task: "T018 Create zerver/lib/channel_feeds/items.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run quickstart Scenario 1 and the US1 test modules.
5. Demo the add-feed flow if ready.

### Incremental Delivery

1. Setup and Foundational: foundation ready.
2. US1: add a feed (MVP).
3. US2: feed links (feeds out).
4. US3: ownership continuity.
5. US4 to US8 (P2): company network, credentials, failures, preview diagnostics, channel panel.
6. US9 (GA) and US10: OPML, RSS migration.

Each story adds value without breaking the earlier ones. Commits follow plan.md's commit sequence, and the REVIEW gates in Notes apply.

---

## Notes

1. **Tests are included.** The spec does not ask for them, but AGENTS.md requires tests for every server change, and plan.md lists the test modules. Test tasks are written before the code they cover.
2. **`CHANNEL_FEEDS_ENABLED` defaults to off** (T002). plan.md does not set a default, and an off default means an operator opts in. Dev setups turn it on (quickstart.md).
3. **Topic renames (FR-34) are not yet designed.** Zulip topic narrows are name-based, so a renamed topic cannot be followed by name, and the feed-link canonical path cannot survive a rename as the spec requires. Decide before T036 and T037: either accept and document the limit in the help center (T082), or key the link on a stable message anchor. Record the decision in `research.md`.
4. **The signed-link endpoint is missing from the contracts.** The web app cannot sign links, because the secret stays on the server. T037 adds `GET /json/users/me/feed_link`, and `contracts/feeds-api.md` and `zerver/openapi/zulip.yaml` are updated in the same commit.
5. **Migrating from `zulip_rss` must not repost.** FR-8 posts the newest 3 items on save, which can repeat items the bot already posted. T079 therefore seeds every current item as seen, without posting. Items the bot posted that have since left the source feed cannot be matched, and that gap is accepted.
6. **REVIEW gates** (plan.md commits marked REVIEW): T001 (dependency), T007, T008 and T009 (migrations), T010 (plan mapping), T052 (company-network route), T058 (credential encryption), and the signing commit in US2. The matching work can be drafted, but it must not merge until the maintainer confirms.
7. **Phase 11 (US9) is GA scope** and is excluded from the beta. Its tasks are listed so the phase can start without re-planning.

## Implementation Summary

- Total tasks: 87
- Setup: 3; Foundational: 7; US1: 21; US2: 12; US3: 7; US4: 6; US5: 5; US6: 4; US7: 4; US8: 3; US9: 4; US10: 4; Polish: 7.
- Suggested MVP scope: Phases 1 to 3 (Setup, Foundational, US1), 31 tasks.
- Independent test criteria: each story's **Independent Test** line in its phase above.
