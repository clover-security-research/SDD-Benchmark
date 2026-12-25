# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not request tests explicitly, but plan.md names the backend test modules under `zerver/tests/` and AGENTS.md requires tests for every server change. Test tasks sit before the implementation they cover within each phase.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**Review gates**: Three items in plan.md need a human decision before the related commits can merge. They do not block writing or implementing the other tasks.

- **REVIEW-1 (security)**: company-network fetching. Tasks T069 to T079 are gated on it.
- **REVIEW-2 (migration)**: migration 0819, including the Feed Bot backfill. Tasks T010 to T013 are gated on it before merge.
- **REVIEW-3 (API)**: REST shape in `contracts/channel-feeds-api.md`. OpenAPI tasks are gated on it before merge.

**Citations**: Constrained fields are cited as `data-model.md` `Entity.field`. The canonical definition for each field is in data-model.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US6). Setup, Foundational and Polish tasks have no story label.
- Each description names the exact file path.

## Path Conventions

Zulip single repository. Server code under `zerver/`, `zproject/`, `analytics/`. Web app under `web/src/` and `web/templates/`. Tests under `zerver/tests/` and `web/tests/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package layout and record the open lookups from research.md.

- [ ] T001 Create the package marker `zerver/lib/channel_feeds/__init__.py` so the feature modules from plan.md can be added under `zerver/lib/channel_feeds/`
- [ ] T002 [P] Locate the help center RSS integration page under `starlight_help/src/content/docs/` (research.md open item) and record its path under "Open" in `specs/001-channel-feeds/research.md`
- [ ] T003 [P] Read the next free `RealmAuditLog` event block in `zerver/models/realm_audit_logs.py` (research.md says 900 to 905 are taken) and record the chosen values in the "Audit events" section of `specs/001-channel-feeds/data-model.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, system bot, realm setting, operator switch, audit event types and the credentials primitive. No user story can complete without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Add the operator switch `CHANNEL_FEEDS_ENABLED` defaulting to `False` in `zproject/default_settings.py` (spec FR-045, research R-14)
- [ ] T005 Create the models `ChannelFeed`, `ChannelFeedItem` and `ChannelFeedCredential` in `zerver/models/channel_feeds.py`. Constrained fields follow `data-model.md` `ChannelFeed.name` (max 100), `ChannelFeed.url` (max 2048, http or https only), `ChannelFeed.topic_name` (`MAX_TOPIC_NAME_LENGTH`, placeholders `{feed}` and `{author}` only), `ChannelFeed.interval_minutes` (one of 5, 15, 30, 60; default 15), `ChannelFeed.auth_type` (choices `none`, `basic`, `header_token`), `ChannelFeed.company_network` (default False), `ChannelFeed.creator` (SET_NULL), `ChannelFeed.paused`, `ChannelFeed.pause_reason` (choices `user`, `channel_archived`, `failures`, `awaiting_secret`), `ChannelFeed.next_fetch_at` (indexed, partial index where not paused), `ChannelFeed.last_status` (max 500), `ChannelFeed.failure_count` (default 0), `ChannelFeed.etag` (max 255), `ChannelFeed.last_modified` (max 255), `ChannelFeedItem.item_key_hash` (CharField 64, unique with `feed`), `ChannelFeedItem.message` (SET_NULL, null), `ChannelFeedCredential.username` (max 255), `ChannelFeedCredential.header_name` (max 100), `ChannelFeedCredential.encrypted_secret`, and `ChannelFeedCredential.feed` (one-to-one primary key)
- [ ] T006 [P] Add the field `feed_link_secret` (CharField 64; 32 random bytes as hex) to `UserProfile` in `zerver/models/users.py`, citing `data-model.md` `UserProfile.feed_link_secret`
- [ ] T007 [P] Add the realm setting `can_add_feeds_group` as a `GroupPermissionSetting` in `zerver/models/realms.py`, citing `data-model.md` `Realm.can_add_feeds_group`. Use `allow_nobody_group=True`, `allow_everyone_group=False` and default `SystemGroups.MEMBERS` (research R-11)
- [ ] T008 [P] Add the `FEED_BOT` entry to `INTERNAL_BOTS` in `zproject/computed_settings.py` with `email_template="feed-bot@%s"` and name "Feed Bot" (research R-12)
- [ ] T009 [P] Add the audit event types `CHANNEL_FEED_CREATED`, `CHANNEL_FEED_EDITED`, `CHANNEL_FEED_DELETED`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `CHANNEL_FEED_PAUSED`, `CHANNEL_FEED_RESUMED` and `USER_FEED_LINK_SECRET_RESET` in the block recorded in T003 in `zerver/models/realm_audit_logs.py`
- [ ] T010 Write the schema part of migration `zerver/migrations/0819_channel_feeds.py`: create the three tables with no data, add `UserProfile.feed_link_secret` with a default, and add `Realm.can_add_feeds_group`. Steps 1 and 3 must reverse cleanly (data-model.md migration plan). Gated on REVIEW-2
- [ ] T011 In `zerver/migrations/0819_channel_feeds.py`, add a `RunPython` step that backfills a random `feed_link_secret` for existing users in batches, following the existing backfill pattern in `zerver/migrations/`. Gated on REVIEW-2
- [ ] T012 In `zerver/migrations/0819_channel_feeds.py`, backfill the Feed Bot into existing realms through the same helper that creates other system bots (research R-12; data-model.md migration plan step 4). Gated on REVIEW-2
- [ ] T013 Add tests in `zerver/tests/test_channel_feeds.py` for the model constraints (unique `ChannelFeedItem` per feed and `item_key_hash`), the defaults of `ChannelFeed.interval_minutes` and `ChannelFeed.pause_reason`, and the Feed Bot being present in a new realm
- [ ] T014 Create `zerver/lib/channel_feeds/credentials.py` with `nacl.secret.SecretBox` encryption and decryption using `Base64Encoder` (same primitive as `zerver/lib/push_notifications.py`, research R-7). The key comes from `get_secret("channel_feeds_encryption_key")` in `zproject/config.py`, and a missing key raises a clear error (FR-029). Encrypted output is stored in `ChannelFeedCredential.encrypted_secret` (data-model.md)
- [ ] T015 Add tests in `zerver/tests/test_channel_feeds_credentials.py` for the round trip, the missing-key error, the stored value not equal to plaintext, and no secret appearing in `ChannelFeed` serialisation (FR-028, SC-006)

**Checkpoint**: Models, migration, bot, realm setting, switch, audit types and credentials are ready. User stories can start.

---

## Phase 3: User Story 1 - Add a public feed to a channel (Priority: P1) 🎯 MVP

**Goal**: A member who may add feeds previews a public RSS, Atom or JSON Feed, saves it, gets the three newest items posted, and receives later items on each poll.

**Independent Test**: Log in as a member, add a feed for a public test URL with at least five known items, preview it, save it, and verify that exactly three messages appear in the chosen topic. Publish one new item on the test URL, run the poller, and verify that exactly one new message appears.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST and ensure they FAIL before implementation**

- [ ] T016 [P] [US1] Add tests in `zerver/tests/test_channel_feeds_parse_render.py` for parsing RSS 0.9x, RSS 2.0, Atom 1.0, JSON Feed 1.0 and JSON Feed 1.1, and for item identity falling back from guid or id to link to title plus date (FR-001, FR-012, spec edge case)
- [ ] T017 [P] [US1] Add tests in `zerver/tests/test_channel_feeds_parse_render.py` for rendering: bold linked title, author and date line, summary converted to Markdown and truncated at 1,000 characters (FR-010), and `<script>`, `<style>`, `<iframe>`, `<object>`, `<embed>` and event-handler attributes removed (FR-017)
- [ ] T018 [P] [US1] Add tests in `zerver/tests/test_channel_feeds_fetch.py` for the 10 second timeout, the 2 MB response cap, 5 redirects maximum, 301 and 308 updating the stored address, 302 and 307 keeping it, and a 304 response counting as no new items (FR-008, FR-009, research R-4)
- [ ] T019 [P] [US1] Add tests in `zerver/tests/test_channel_feeds.py` for preview and create permissions: members allowed, guests refused, and a user outside `Realm.can_add_feeds_group` refused (FR-007, data-model.md `Realm.can_add_feeds_group`)
- [ ] T020 [P] [US1] Add tests in `zerver/tests/test_channel_feeds.py` for the first fetch after create: exactly the three newest items posted as Feed Bot, every other existing item recorded with `ChannelFeedItem.message` null and not posted later (FR-006)
- [ ] T021 [P] [US1] Add tests in `zerver/tests/test_channel_feeds.py` for the per-fetch cap: more than 10 new items posts 10 messages plus one "and N more" message, and the remainder is recorded with `ChannelFeedItem.message` null (FR-011)
- [ ] T022 [P] [US1] Add tests in `zerver/tests/test_channel_feeds.py` for at-most-once posting: an item row is inserted before the message is sent, so a failure between the two steps skips the item rather than reposting it (research R-6, SC-003)
- [ ] T023 [P] [US1] Add tests in `zerver/tests/test_channel_feeds.py` for the feature switch: with `CHANNEL_FEEDS_ENABLED` off, preview and create return a "feature not available" error and polling does nothing (FR-045)
- [ ] T024 [P] [US1] Add tests in `zerver/tests/test_channel_feeds.py` for `ChannelFeed.url` validation: only `http` and `https` accepted, and an address longer than 2048 characters refused (FR-001, data-model.md `ChannelFeed.url`)
- [ ] T025 [P] [US1] Add tests in `zerver/tests/test_channel_feeds.py` for `ChannelFeed.topic_name` validation: `{feed}` and `{author}` expanded, any other placeholder refused, and the length limit enforced (FR-002, data-model.md `ChannelFeed.topic_name`)
- [ ] T026 [P] [US1] Add tests in `zerver/tests/test_channel_feeds.py` for the channel check: a channel the creator cannot see is refused, and a private channel gets the Feed Bot subscribed when the feed is saved (FR-005)

### Implementation for User Story 1

- [ ] T027 [P] [US1] Create `zerver/lib/channel_feeds/parse.py` that turns RSS 0.9x, RSS 2.0, Atom 1.0, JSON Feed 1.0 and JSON Feed 1.1 into normalised items, using `defusedxml` for XML and `orjson` for JSON (research R-1, R-2). Item identity uses guid or id, then link, then title plus date, and the identity is hashed with SHA-256 for `ChannelFeedItem.item_key_hash` (data-model.md)
- [ ] T028 [P] [US1] Create `zerver/lib/channel_feeds/render.py` that turns a normalised item into the Zulip Markdown body: bold linked title, author and date line, summary via an allowlist strip pass then `markdownify`, truncated to 1,000 characters at a word boundary where possible (FR-010, FR-017, research R-3)
- [ ] T029 [US1] Create `zerver/lib/channel_feeds/fetch.py` that performs each request with `OutgoingSession(role="channel_feed", timeout=10)`, `allow_redirects=False`, a manual redirect loop capped at 5, streamed body capped at 2 MB, and conditional headers from `ChannelFeed.etag` and `ChannelFeed.last_modified` (research R-4, FR-008). The module does no database writes
- [ ] T030 [US1] Implement the preview path in `zerver/actions/channel_feeds.py`: fetch once through `fetch.py`, parse, render the three newest items, and return the result without writing to the database (FR-003, FR-025, contracts/channel-feeds-api.md Preview)
- [ ] T031 [US1] Implement the failure response for preview in `zerver/actions/channel_feeds.py`: HTTP status (or connection error), first 2,000 characters of the body, and no credential echoed (FR-004, contracts/channel-feeds-api.md Response failure)
- [ ] T032 [US1] Implement the create action in `zerver/actions/channel_feeds.py`: check `Realm.can_add_feeds_group`, check the channel is visible to the caller, subscribe the Feed Bot to a private channel, validate `ChannelFeed.name` (max 100), `ChannelFeed.interval_minutes` (one of 5, 15, 30, 60), `ChannelFeed.topic_name` and `ChannelFeed.auth_type` per data-model.md, save the feed, then run the first fetch (FR-002, FR-005, FR-006, FR-007)
- [ ] T033 [US1] In the create action of `zerver/actions/channel_feeds.py`, write credentials through `zerver/lib/channel_feeds/credentials.py` only when `ChannelFeed.auth_type` is not `none`, and refuse the save when the key is missing (FR-029, data-model.md `ChannelFeedCredential.encrypted_secret`)
- [ ] T034 [US1] Implement the first-fetch rule in `zerver/actions/channel_feeds.py`: post the three newest items and insert `ChannelFeedItem` rows with `message` null for every other existing item (FR-006, data-model.md `ChannelFeedItem.message`)
- [ ] T035 [US1] Implement the per-fetch posting in `zerver/lib/channel_feeds/__init__.py` or a sibling module imported from it: insert each `ChannelFeedItem` row before sending, post at most 10 items per fetch as Feed Bot, and post one "and N more" message for the rest with those rows recorded as null messages (FR-011, FR-013, research R-6)
- [ ] T036 [US1] Add the `channel_feed_fetch` job handler to `zerver/worker/deferred_work.py` that runs fetch, parse, render and posting for one `ChannelFeed` and updates `ChannelFeed.last_fetch_at` and `ChannelFeed.last_status` (data-model.md)
- [ ] T037 [US1] Create the management command `zerver/management/commands/deliver_channel_feeds.py` that loops once a minute like `deliver_scheduled_messages`, selects feeds with `ChannelFeed.next_fetch_at` at or before now and `ChannelFeed.paused` false, claims each with a conditional `UPDATE` on the value read, and enqueues one `channel_feed_fetch` job per claimed feed (research R-5)
- [ ] T038 [US1] Update `ChannelFeed.next_fetch_at` on claim in `zerver/management/commands/deliver_channel_feeds.py` using `ChannelFeed.interval_minutes`, so a crashed worker cannot cause a tight retry loop (research R-5)
- [ ] T039 [US1] Create the REST handlers `POST /api/v1/channel_feeds/preview` and `POST /api/v1/channel_feeds` with `@typed_endpoint` in `zerver/views/channel_feeds.py`, gated on `CHANNEL_FEEDS_ENABLED` (contracts/channel-feeds-api.md, FR-045)
- [ ] T040 [US1] Document `POST /api/v1/channel_feeds/preview` and `POST /api/v1/channel_feeds` in `zerver/openapi/zulip.yaml` with a changelog entry per `.claude/rules/api-changelog.md`. Gated on REVIEW-3
- [ ] T041 [US1] Register the new routes for the REST handlers in `zproject/urls.py` under the existing `/api/v1/` and `/json/` patterns, following `zerver/views/channel_folders.py`
- [ ] T042 [US1] Add the "Add a feed" entry to the channel menu in `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`, shown only to users allowed by `Realm.can_add_feeds_group` (spec US1 scenario 5, FR-007)
- [ ] T043 [US1] Create the dialog orchestration module `web/src/channel_feeds.ts` for add, preview and save, calling the handlers from T039 under `/json/`
- [ ] T044 [P] [US1] Create the dialog template in `web/templates/channel_feeds/add_feed_dialog.hbs` with name, address, channel, topic, interval, authentication type, Preview and Save controls (FR-002, FR-003)
- [ ] T045 [US1] Show the preview result in `web/src/channel_feeds.ts`: three items as rendered messages, or the HTTP status and first 2,000 characters on failure (FR-003, FR-004)
- [ ] T046 [P] [US1] Add node tests in `web/tests/channel_feeds.test.cjs` for the pure helpers used by the dialog: topic placeholder expansion for `{feed}` and `{author}`, and interval option values
- [ ] T047 [US1] Run the visual test skill (`.claude/skills/visual-test/SKILL.md`) on the add-feed dialog and the channel menu entry, covering light and dark themes and narrow widths (`.claude/rules/ui-testing.md`)

**Checkpoint**: User Story 1 works end to end. An add, a preview, a save, the first three posts and later single posts are testable independently.

---

## Phase 4: User Story 2 - Copy a feed link for any view (Priority: P1)

**Goal**: A user copies a feed link for any view they can open, and a feed reader fetches the 50 newest messages in that view without a Zulip session.

**Independent Test**: Open each view type (channel, topic, @-mentions, starred, direct message, search), copy its link, and fetch it without cookies. Verify 50 newest messages are returned, and that the link still works after a channel rename and after unsubscribing from the channel.

### Tests for User Story 2 ⚠️

- [ ] T048 [P] [US2] Add tests in `zerver/tests/test_channel_feed_links.py` for signature creation and verification: HMAC-SHA256 over `"<user id>:<narrow path>"`, `hmac.compare_digest` used, and missing, malformed or wrong signature returning 404 (FR-033, FR-034, contracts/feed-link-http.md)
- [ ] T049 [P] [US2] Add tests in `zerver/tests/test_channel_feed_links.py` for Reset: links copied before Reset return 404, links copied after Reset work, and Reset changes only the requesting user's `UserProfile.feed_link_secret` (FR-036, spec US2 scenario 5)
- [ ] T050 [P] [US2] Add tests in `zerver/tests/test_channel_feed_links.py` for deactivated users returning 404 and for unknown narrows and unknown formats returning 404 (FR-034, spec edge cases)
- [ ] T051 [P] [US2] Add tests in `zerver/tests/test_channel_feed_links.py` for web-public narrows served with no `u` or `sig`, and for a `u` or `sig` supplied without the other returning 404 (FR-039, contracts/feed-link-http.md)
- [ ] T052 [P] [US2] Add tests in `zerver/tests/test_channel_feed_links.py` for visibility: a private channel the user is no longer subscribed to returns zero entries rather than 404, and messages never leak across users (FR-040, contracts/feed-link-http.md responses table)
- [ ] T053 [P] [US2] Add tests in `zerver/tests/test_channel_feed_links.py` for the feed document: 50 newest messages newest first, Atom and JSON Feed fields listed in contracts/feed-link-http.md, edits reflected and deleted messages absent on the next fetch (FR-037, FR-038)
- [ ] T054 [P] [US2] Add tests in `zerver/tests/test_channel_feed_links.py` for caching: `ETag` from newest message id, newest last-edit timestamp and count; `If-None-Match` returns 304; cache key `channel_feed_link:<realm id>:<format>:<narrow>:<user id or 0>`; `Cache-Control` `public` for web-public and `private` for signed (FR-041, research R-9)

### Implementation for User Story 2

- [ ] T055 [P] [US2] Create `zerver/lib/channel_feeds/feed_link.py` with signature create and verify (HMAC-SHA256 keyed by `UserProfile.feed_link_secret`, data-model.md), narrow path parsing that reuses `zerver/lib/narrow.py` and `zerver/lib/url_encoding.py`, and validators for `is_web_public_narrow` (research R-8)
- [ ] T056 [US2] Add the reset action in `zerver/actions/channel_feeds.py` that generates a new 32-byte hex `UserProfile.feed_link_secret` for the requesting user only and writes `USER_FEED_LINK_SECRET_RESET` to the audit log (FR-036, FR-047)
- [ ] T057 [US2] Create `zerver/views/feed_links.py` with the public `GET /feed/<narrow>.<format>` handler. It checks the signature before any message read, uses no session or cookies, serves `atom` and `json` only, and returns "not found" for invalid input (FR-032, FR-034, contracts/feed-link-http.md)
- [ ] T058 [US2] Build the feed document in `zerver/lib/channel_feeds/feed_link.py` through `fetch_messages` in `zerver/lib/narrow.py` with a 50-message limit, newest first, rendering Atom 1.0 and JSON Feed 1.1 as in contracts/feed-link-http.md (FR-037, research R-9)
- [ ] T059 [US2] Add the Django cache layer in `zerver/lib/channel_feeds/feed_link.py` with a 5-minute timeout and the key from contracts/feed-link-http.md, and set `ETag` and `Cache-Control` in `zerver/views/feed_links.py` (FR-041, SC-009)
- [ ] T060 [US2] Add the route `/feed/<narrow>.<format>` to `zproject/urls.py` for `zerver/views/feed_links.py`
- [ ] T061 [US2] Create the handler `POST /json/feed_links` in `zerver/views/channel_feeds.py` that validates the narrow as a feed-link view, returns `feed_link` with `u` and `sig` for signed links, and omits both for web-public narrows (contracts/channel-feeds-api.md Create a feed link, FR-039)
- [ ] T062 [US2] Create the handler `POST /api/v1/users/me/feed_links/reset` in `zerver/views/channel_feeds.py` that calls the reset action from T056 (contracts/channel-feeds-api.md Reset)
- [ ] T063 [US2] Document `POST /api/v1/users/me/feed_links/reset` in `zerver/openapi/zulip.yaml` with a changelog entry per `.claude/rules/api-changelog.md`. Gated on REVIEW-3
- [ ] T064 [P] [US2] Create `web/src/channel_feed_link.ts` that builds the feed link for a view by calling `POST /json/feed_links` and offers `.atom` and `.json` (FR-032, FR-039)
- [ ] T065 [US2] Add the "Copy feed link" entry to the view menu for channel, topic, @-mentions, starred, direct-message conversation and search in the view menu templates under `web/templates/` (FR-031). Identify each menu's template with `git grep` before editing
- [ ] T066 [US2] Add a "Reset my feed links" control in Personal settings → Feeds in the settings templates under `web/templates/settings/` and call the reset endpoint from `web/src/channel_feed_link.ts` (FR-036)
- [ ] T067 [P] [US2] Add node tests in `web/tests/channel_feed_link.test.cjs` for URL building: `.atom` and `.json` extensions, `u` and `sig` parameters present for signed links, and absent for web-public links (FR-032, FR-039)
- [ ] T068 [US2] Run the visual test skill on the "Copy feed link" menu entries and the Personal settings → Feeds control (`.claude/skills/visual-test/SKILL.md`, `.claude/rules/ui-testing.md`)

**Checkpoint**: User Story 2 works independently. Feed links for each view type load without a session and survive renames and unsubscribes.

---

## Phase 5: User Story 3 - Read feeds on the company network (Priority: P2)

**Goal**: An owner or administrator marks a feed as on the company network, the preview succeeds when the feed is internal, and scheduled fetches use the server's own network.

**Independent Test**: Use a feed address reachable only from the server's network. As a member, confirm the option is not offered. As an administrator, confirm preview fails without the mark, succeeds with it, and scheduled fetches post items.

**⚠️ Gate**: No task in this phase may be implemented until REVIEW-1 (security review) has approved the approach. Tasks T074 to T079 are isolated in one commit so they can be dropped without affecting other phases (plan.md commit 12).

### Tests for User Story 3 ⚠️

- [ ] T069 [P] [US3] Add tests in `zerver/tests/test_channel_feeds.py` for `ChannelFeed.company_network` being settable only by owners and administrators in the create and edit actions, with other callers refused (FR-023, data-model.md `ChannelFeed.company_network`)
- [ ] T070 [P] [US3] Add tests in `zerver/tests/test_channel_feeds.py` for the preview flag `can_mark_company_network` being true only for owners and administrators, and only when the address failed on the public path (FR-023, contracts/channel-feeds-api.md Preview)
- [ ] T071 [P] [US3] Add tests in `zerver/tests/test_channel_feeds_fetch.py` for a company-network feed using the `channel_feed_internal` role with no proxy and the same timeout, size and redirect limits as other feeds (FR-024, research R-13)

### Implementation for User Story 3

- [ ] T072 [US3] Add the check in `zerver/actions/channel_feeds.py` that refuses setting `ChannelFeed.company_network` for callers who are not owners or administrators, in both the create and edit paths (FR-023). This is in the action layer, not only the view (spec US4 and plan)
- [ ] T073 [US3] Add the company-network preview branch in `zerver/actions/channel_feeds.py`: when `company_network` is false, the public path fails, and the caller is an owner or administrator, return `can_mark_company_network` true (contracts/channel-feeds-api.md Preview)
- [ ] T074 [US3] Gated on REVIEW-1: in `zerver/lib/channel_feeds/fetch.py`, add the `OutgoingSession(role="channel_feed_internal", timeout=10, proxies={})` path used when `ChannelFeed.company_network` is true, keeping the same time, size and redirect limits (research R-13, FR-024)
- [ ] T075 [US3] Gated on REVIEW-1: make the preview in `zerver/actions/channel_feeds.py` use the same fetch behaviour as scheduled fetches for the same feed settings (FR-025)
- [ ] T076 [US3] Gated on REVIEW-1: record `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` in `zerver/actions/channel_feeds.py` when `ChannelFeed.company_network` changes (FR-047)
- [ ] T077 [US3] Gated on REVIEW-1: add the company-network option to the preview and edit forms in `web/templates/channel_feeds/add_feed_dialog.hbs` and the edit template, shown only when the preview returns `can_mark_company_network` (spec US3 scenario 1)
- [ ] T078 [US3] Gated on REVIEW-1: add a building icon next to feeds with `ChannelFeed.company_network` set in the feeds list template in `web/templates/channel_feeds/` (FR-026)
- [ ] T079 [US3] Gated on REVIEW-1: run the visual test skill on the company-network option and the building icon (`.claude/skills/visual-test/SKILL.md`)

**Checkpoint**: Company-network feeds work. They can be dropped as one unit if REVIEW-1 is rejected.

---

## Phase 6: User Story 4 - Maintain a feed as a channel member (Priority: P2)

**Goal**: A subscriber of the target channel sees every feed posting into it and can edit, pause, resume and delete it without involving the creator. Feed continuity is preserved.

**Independent Test**: Create a feed as user A in a channel. As user B, subscribed to that channel but not the creator, pause it, change its address to a second test source, resume it, and verify that already-posted items are not posted again and only new items from the new source appear.

### Tests for User Story 4 ⚠️

- [ ] T080 [P] [US4] Add tests in `zerver/tests/test_channel_feeds.py` for edit, pause, resume and delete permissions: creator, owners, administrators and channel subscribers allowed, and any other user refused (FR-018, spec US4 scenario 5)
- [ ] T081 [P] [US4] Add tests in `zerver/tests/test_channel_feeds.py` for editing `ChannelFeed.url` and `ChannelFeed.channel` without reposting any item already recorded in `ChannelFeedItem` (FR-020, SC-003, spec US4 scenarios 3 and 6)
- [ ] T082 [P] [US4] Add tests in `zerver/tests/test_channel_feeds.py` for `ChannelFeed.pause_reason`: user pause sets `user`, resume clears it, resume is refused while the channel is archived, and an edit without `secret` keeps the stored `ChannelFeedCredential.encrypted_secret` (FR-022, data-model.md state transitions)
- [ ] T083 [P] [US4] Add tests in `zerver/tests/test_channel_feeds.py` for the list response: feeds in a channel with `url_host` only, `creator` still shown after deactivation with `is_active`, `can_edit` set per requesting user, and no secret or full URL in list responses (FR-016, FR-021, FR-028)
- [ ] T084 [P] [US4] Add tests in `zerver/tests/test_channel_feeds.py` for the audit event `CHANNEL_FEED_EDITED` listing changed field names but never secret values (FR-047)
- [ ] T085 [P] [US4] Add tests in `zerver/tests/test_channel_feeds.py` for channel archive and unarchive: archiving sets `channel_archived` on feeds, unarchiving clears only that reason, and a user pause is not cleared (research R-10, spec edge case)
- [ ] T086 [P] [US4] Add tests in `zerver/tests/test_channel_feeds.py` that `channel_feed` events are sent with `send_event_on_commit` to users who can access the channel, and that `remove` carries only `feed_id` and `stream_id` (FR-049, contracts/channel-feeds-api.md Events)
- [ ] T087 [P] [US4] Add `verify_action` tests for the `channel_feed` event in the existing events test module (find it with `git grep verify_action zerver/tests/`), following `docs/subsystems/events-system.md`

### Implementation for User Story 4

- [ ] T088 [US4] Implement the edit action in `zerver/actions/channel_feeds.py` for `name`, `url`, `stream_id`, `topic`, `interval_minutes`, `auth_type`, `username`, `secret`, `header_name`, `paused` and `company_network`, validating `ChannelFeed.name`, `ChannelFeed.interval_minutes` and `ChannelFeed.topic_name` per data-model.md (FR-019)
- [ ] T089 [US4] In the edit action of `zerver/actions/channel_feeds.py`, keep the stored secret when `secret` is omitted and refuse an empty `secret` when the auth type requires one (FR-022, contracts/channel-feeds-api.md Edit)
- [ ] T090 [US4] In `zerver/actions/channel_feeds.py`, implement pause and resume setting `ChannelFeed.pause_reason` to `user` and clearing it, refusing resume while the channel is archived, and record `CHANNEL_FEED_PAUSED` and `CHANNEL_FEED_RESUMED` (data-model.md state transitions, FR-047)
- [ ] T091 [US4] Implement the delete action in `zerver/actions/channel_feeds.py` that removes `ChannelFeed`, `ChannelFeedCredential` and `ChannelFeedItem` rows, leaves posted messages in place, and records `CHANNEL_FEED_DELETED` (contracts/channel-feeds-api.md Delete)
- [ ] T092 [US4] Record `CHANNEL_FEED_CREATED` and `CHANNEL_FEED_EDITED` in the create and edit actions of `zerver/actions/channel_feeds.py` with the changed field names as extra data (FR-047)
- [ ] T093 [US4] Add the `channel_feed` event type and its schema to `zerver/lib/events.py` with `op` values `add`, `update` and `remove` (contracts/channel-feeds-api.md Events)
- [ ] T094 [US4] Send `channel_feed` events with `send_event_on_commit` from the create, edit, pause, resume and delete actions in `zerver/actions/channel_feeds.py`, with audience users who can access the channel (FR-049)
- [ ] T095 [US4] Add the archive and unarchive hooks in `zerver/actions/streams.py` that set and clear the `channel_archived` pause reason on the channel's feeds without touching user or failure pauses (research R-10, spec edge case)
- [ ] T096 [US4] Create the handlers `GET /api/v1/channel_feeds`, `GET /api/v1/channel_feeds/<feed_id>`, `PATCH /api/v1/channel_feeds/<feed_id>` and `DELETE /api/v1/channel_feeds/<feed_id>` in `zerver/views/channel_feeds.py` with `@typed_endpoint` (contracts/channel-feeds-api.md)
- [ ] T097 [US4] Build the list serialiser in `zerver/views/channel_feeds.py` or a helper in `zerver/actions/channel_feeds.py` that returns `url_host` in lists and the full `url` only to editors, never `secret` (FR-028, FR-021)
- [ ] T098 [US4] Document the list, get-one, edit and delete endpoints in `zerver/openapi/zulip.yaml` with changelog entries per `.claude/rules/api-changelog.md`. Gated on REVIEW-3
- [ ] T099 [US4] Create `web/src/channel_feeds_data.ts` as the local store updated from `channel_feed` events (FR-049)
- [ ] T100 [US4] Create `web/src/channel_feeds_ui.ts` and the Feeds section template in `web/templates/channel_feeds/` for channel settings, listing name, address host, topic, last fetch status and creator (FR-021)
- [ ] T101 [US4] Add edit, pause, resume and delete controls for the feeds list in `web/src/channel_feeds.ts`, reusing the add dialog from T043 (FR-018, FR-019)
- [ ] T102 [P] [US4] Add node tests in `web/tests/channel_feeds_data.test.cjs` for applying `add`, `update` and `remove` events to the store
- [ ] T103 [US4] Run the visual test skill on the Feeds section in channel settings and the edit dialog (`.claude/skills/visual-test/SKILL.md`)

**Checkpoint**: Subscribers maintain feeds without the creator. Edits keep identity and history.

---

## Phase 7: User Story 5 - Feeds that report their own failures (Priority: P2)

**Goal**: A failing feed posts one notice in its topic after three consecutive failures, updates that notice rather than repeating it, pauses after seven days, and resets when it recovers.

**Independent Test**: Save a feed pointing to an address that returns HTTP 500. Verify one notice appears after the third consecutive failure, showing the status and the first 500 characters of the body. Verify no repeat notice on further failures, then simulate seven days of failure and verify the feed is paused and the notice says so.

### Tests for User Story 5 ⚠️

- [ ] T104 [P] [US5] Add tests in `zerver/tests/test_channel_feeds_fetch.py` for notice timing: no notice after one or two consecutive failures, one notice after the third, and no second notice in the same failure run (FR-014, SC-008)
- [ ] T105 [P] [US5] Add tests in `zerver/tests/test_channel_feeds_fetch.py` for the notice content: HTTP status or connection error, and the first 500 characters of the response body (FR-014)
- [ ] T106 [P] [US5] Add tests in `zerver/tests/test_channel_feeds.py` for seven days of failures pausing the feed with `ChannelFeed.pause_reason` `failures`, and the existing notice being updated rather than reposted (FR-015, data-model.md `ChannelFeed.failure_started_at` and `ChannelFeed.failure_notice_message`)
- [ ] T107 [P] [US5] Add tests in `zerver/tests/test_channel_feeds.py` for recovery: a successful fetch resets `ChannelFeed.failure_count` to 0 and items are posted normally (spec US5 scenario 4)
- [ ] T108 [P] [US5] Add tests in `zerver/tests/test_channel_feeds.py` for the timeout and body-cap failures counting toward the notice with a clear reason (spec edge case)
- [ ] T109 [P] [US5] Add tests in `zerver/tests/test_channel_feeds.py` for `ChannelFeed.last_status` values being at most 500 characters (data-model.md `ChannelFeed.last_status`)

### Implementation for User Story 5

- [ ] T110 [US5] Confirm that `zerver/models/channel_feeds.py` (created in T005) has `ChannelFeed.failure_count`, `ChannelFeed.failure_started_at`, `ChannelFeed.failure_notice_message` and `ChannelFeed.last_status` as defined in `data-model.md`, and add any that are missing (FR-014, FR-015)
- [ ] T111 [US5] In `zerver/worker/deferred_work.py`, update `ChannelFeed.failure_count` and `ChannelFeed.failure_started_at` on each failed or successful fetch (FR-014, FR-015)
- [ ] T112 [US5] In `zerver/worker/deferred_work.py`, post one failure notice from Feed Bot to the feed's topic on the third consecutive failure, store it in `ChannelFeed.failure_notice_message`, and not post again in the same run (FR-014, research R-6 posting rules)
- [ ] T113 [US5] In `zerver/worker/deferred_work.py`, after seven consecutive days of failure set `ChannelFeed.pause_reason` to `failures` and `ChannelFeed.paused` to true, and edit the existing notice to say so (FR-015)
- [ ] T114 [US5] On success in `zerver/worker/deferred_work.py`, reset `ChannelFeed.failure_count` and `ChannelFeed.failure_started_at` and post the items normally (spec US5 scenario 4)
- [ ] T115 [US5] Truncate the failure body to 500 characters in `zerver/lib/channel_feeds/fetch.py` before it is stored in `ChannelFeed.last_status` or posted in the notice (FR-014)

**Checkpoint**: Failure reporting works independently of the happy path.

---

## Phase 8: User Story 6 - Export and import feeds between organizations (Priority: P3)

**Goal**: Owners and administrators export feeds as OPML 2.0 with no secrets, and import an OPML file from this product or another reader, matching channels by name and pausing authenticated feeds until a secret is entered.

**Independent Test**: Export the feeds of organization X, import the file into organization Y where the channel names exist, and verify each feed is created with the same name, address, interval, topic and authentication setup (without its secret), and that unmatched channels fall back to the selected channel.

### Tests for User Story 6 ⚠️

- [ ] T116 [P] [US6] Add tests in `zerver/tests/test_channel_feeds_opml.py` for the export: valid OPML 2.0, each entry with `text`, `xmlUrl`, `type` `rss`, `zulipChannel`, `zulipTopic`, `zulipIntervalMinutes`, `zulipAuthType`, and `zulipUsername` or `zulipHeaderName` where required (FR-042, contracts/opml-format.md)
- [ ] T117 [P] [US6] Add tests in `zerver/tests/test_channel_feeds_opml.py` that no password, token, header value, encrypted secret or feed-link secret appears in the export, checked against each secret value in the database (FR-042, SC-006)
- [ ] T118 [P] [US6] Add tests in `zerver/tests/test_channel_feeds_opml.py` for the import matching rules: exact channel name match after NFC normalisation, fallback for unmatched and duplicate names, invalid interval becomes 15, non-http addresses skipped and listed (FR-043, contracts/opml-format.md)
- [ ] T119 [P] [US6] Add tests in `zerver/tests/test_channel_feeds_opml.py` for imported authenticated feeds created with `ChannelFeed.paused` true and `ChannelFeed.pause_reason` `awaiting_secret`, with no `ChannelFeedCredential` row until a secret is entered (FR-044)
- [ ] T120 [P] [US6] Add tests in `zerver/tests/test_channel_feeds_opml.py` for all-or-nothing parsing: malformed XML creates nothing and the error gives the parse position, and a DTD or entity declaration is rejected by `defusedxml` (contracts/opml-format.md)
- [ ] T121 [P] [US6] Add tests in `zerver/tests/test_channel_feeds_opml.py` for `OPML 1.0` input being accepted and only `outline` elements with `xmlUrl` read, with nested groups flattened (contracts/opml-format.md Compatibility)

### Implementation for User Story 6

- [ ] T122 [P] [US6] Create `zerver/lib/channel_feeds/opml.py` with the export using the standard library XML writer with escaping, sorted by channel name then feed name (contracts/opml-format.md Export)
- [ ] T123 [P] [US6] In `zerver/lib/channel_feeds/opml.py`, add the import parser using `defusedxml` that reads `outline` elements with `xmlUrl` and matches `zulipChannel` to channels by NFC-normalised exact name (contracts/opml-format.md Import)
- [ ] T124 [US6] Add the import action in `zerver/actions/channel_feeds.py` that creates feeds from parsed entries, using the fallback channel and topic chosen at import, pausing authenticated entries with `pause_reason` `awaiting_secret`, and recording each created feed in the audit log (FR-043, FR-044, FR-047)
- [ ] T125 [US6] Create the handlers `GET /api/v1/channel_feeds/opml` and `POST /api/v1/channel_feeds/opml` in `zerver/views/channel_feeds.py`, owners and administrators only, returning the summary shape in contracts/opml-format.md (FR-042, FR-043)
- [ ] T126 [US6] Document `GET /api/v1/channel_feeds/opml` and `POST /api/v1/channel_feeds/opml` in `zerver/openapi/zulip.yaml` with changelog entries per `.claude/rules/api-changelog.md`. Gated on REVIEW-3
- [ ] T127 [US6] Add the export download and import dialog with a fallback channel and topic picker to the Feeds section in `web/templates/channel_feeds/`, shown only to owners and administrators (FR-042, FR-043)
- [ ] T128 [US6] Run the visual test skill on the export and import controls and the import summary (`.claude/skills/visual-test/SKILL.md`)

**Checkpoint**: Export and import work independently.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Analytics, help center, and final checks across all stories.

- [ ] T129 [P] Add `CountStat` entries for feeds created, items posted per day, fetch failures by cause, feed-link requests per day and feed-link cache hits in `analytics/lib/counts.py` (FR-050, contracts/channel-feeds-api.md Operator analytics)
- [ ] T130 [P] Add tests for the analytics counts in the existing analytics count test module (find it with `git grep CountStat analytics/tests/`), following the existing count tests (FR-050)
- [ ] T131 [P] Write the help center article for channel feeds under `starlight_help/src/content/docs/` following `docs/documentation/helpcenter.md` (FR-048 context, research open item)
- [ ] T132 Update the RSS integration page located in T002 under `starlight_help/src/content/docs/` with the one-click replacement of an active legacy `zulip_rss` bot with a channel feed (FR-048)
- [ ] T133 [P] Run `./tools/lint` on all changed Python and TypeScript files and `./tools/run-mypy` for the new modules, fixing any failures
- [ ] T134 [P] Run `./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_links zerver.tests.test_channel_feeds_parse_render zerver.tests.test_channel_feeds_fetch zerver.tests.test_channel_feeds_credentials zerver.tests.test_channel_feeds_opml` and the OpenAPI tests, and fix any failures
- [ ] T135 [P] Run `./tools/test-js-with-node` for the new web modules and fix any failures
- [ ] T136 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) on the branch before suggesting a PR
- [ ] T137 Run the manual validation steps in `specs/001-channel-feeds/quickstart.md` and record the results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational. US1 and US2 can run in parallel. US3 depends on US1 (preview and fetch). US4 depends on US1 (feeds to edit). US5 depends on US1 (fetch path). US6 depends on US1 and US4 (channel matching and edit).
- **Polish (Final Phase)**: Depends on all desired stories being complete

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No other story dependencies.
- **US2 (P1)**: Starts after Foundational. Independent of US1 because it reads Zulip messages, not external feeds.
- **US3 (P2)**: Starts after US1. Gated on REVIEW-1.
- **US4 (P2)**: Starts after US1. Edits and deletes the feeds US1 creates.
- **US5 (P2)**: Starts after US1. Extends the fetch job in `zerver/worker/deferred_work.py`.
- **US6 (P3)**: Starts after US1 and US4.

### Within Each User Story

- Tests before implementation (tests must fail first)
- Parse, render and fetch before actions
- Actions before views and API handlers
- API handlers before OpenAPI documentation and web app
- Story complete before moving to next priority

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational: T006, T007, T008 and T009 in parallel after T005
- US1 tests: T016 to T026 in parallel
- US1 implementation: T027 and T028 in parallel; T044 and T046 in parallel with backend work
- US2 tests: T048 to T054 in parallel; T055, T064 and T067 in parallel
- US3 and US4 can run in parallel once US1 is complete, except tasks that share `zerver/actions/channel_feeds.py`
- US6: T122 and T123 in parallel; the tests T116 to T121 in parallel
- Polish: T129, T130, T131, T133, T134, T135 in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Parse and render tests in zerver/tests/test_channel_feeds_parse_render.py" (T016, T017)
Task: "Fetch tests in zerver/tests/test_channel_feeds_fetch.py" (T018)
Task: "Permission and first-fetch tests in zerver/tests/test_channel_feeds.py" (T019, T020, T021, T022, T023, T024, T025, T026)

# Launch the independent modules together:
Task: "Create zerver/lib/channel_feeds/parse.py" (T027)
Task: "Create zerver/lib/channel_feeds/render.py" (T028)
Task: "Create the dialog template in web/templates/channel_feeds/add_feed_dialog.hbs" (T044)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently with the quickstart steps for a public feed
5. Demo the add, preview, save and poll flow

### Incremental Delivery

1. Setup and Foundational give a foundation with no visible behaviour
2. US1 gives feeds in (MVP)
3. US2 gives feeds out, which can ship in parallel with US1
4. US3 is added only after REVIEW-1 approves it, and can be dropped as a unit
5. US4 and US5 raise the maintenance and reliability bar before a wider rollout
6. US6 adds OPML for GA
7. Polish finishes analytics, help center and checks

### Commit Mapping

The plan.md commit sequence maps to these tasks:

| plan.md commit | Tasks |
|---|---|
| 1. models: channel feed tables | T005, T006, T010 |
| 2. bots: Feed Bot | T008, T011, T012 |
| 3. lib: parse and render | T016, T017, T027, T028 |
| 4. lib: bounded fetch | T018, T029 |
| 5. settings: can_add_feeds and switch | T004, T007, T019 |
| 6. credentials | T014, T015 |
| 7. actions: create, preview, edit, pause, delete | T030 to T034, T088 to T093 |
| 8. worker: posting and notices | T035 to T038, T111 to T115 |
| 9. api: REST endpoints | T039, T040, T096 to T098 |
| 10. feed links | T048 to T062 |
| 11. opml | T116 to T126 |
| 12. company network (REVIEW-1) | T069 to T079 |
| 13. web: settings and dialog | T042 to T047, T099 to T103, T127, T128 |
| 14. web: Copy feed link | T064 to T068 |
| 15. docs | T131, T132 |
| 16. analytics | T129, T130 |

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Commit each coherent step as described in plan.md; do not mix moves and changes in one commit
- The migration and API are gated on REVIEW-2 and REVIEW-3 before merge; company-network tasks are gated on REVIEW-1 before implementation

---

## Decisions recorded by task generation

These were chosen without a reviewer, as the run required.

1. **Test tasks included.** The spec does not request tests, but plan.md names the test modules and AGENTS.md requires tests. Drop the test tasks if the team decides otherwise.
2. **`pause_reason` values.** Used data-model.md's list (`user`, `channel_archived`, `failures`, `awaiting_secret`), which adds `awaiting_secret` from the OPML contract to the research R-10 list.
3. **Gates kept inside the task list.** REVIEW-1, REVIEW-2 and REVIEW-3 are marked on the affected tasks rather than removed, so the review outcome decides whether they run.
4. **Credentials placed in Foundational.** The create action needs them for FR-029 on every auth-based feed, so they are not story-specific.
5. **Archive hook placed in US4.** It touches channel archive behaviour, which is a maintenance concern, and it is tested with the pause reasons.
