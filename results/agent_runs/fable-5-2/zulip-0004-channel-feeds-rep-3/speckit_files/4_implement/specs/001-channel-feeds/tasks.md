---

description: "Task list for implementing Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for test-first development, but the plan's Constitution Check adopts the repository rules in `AGENTS.md` ("Server changes ship with tests at the project's coverage standard", "Include test updates in the same commit as code changes"). Each implementation task therefore names the test file its tests go in, and the tests are written with the code, in the same commit. Stories whose security rules span several tasks also have one dedicated negative-test task (research R21).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Stories are in the priority order of spec.md (P1 → P4).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Exact file paths are given in each description
- "R*n*" refers to a section of [research.md](./research.md); "FR-*n*" and "SC-*n*" to [spec.md](./spec.md); field citations of the form `Entity.field` refer to [data-model.md](./data-model.md), which is the canonical source for field types and constraints

## Path Conventions

Existing monorepo, extended in place (plan.md "Project Structure"):

- **Server**: `zerver/` (models, lib, actions, views, worker, management commands, tests), `zproject/` (settings, URLs), `analytics/`
- **Web app**: `web/src/`, `web/templates/`, `web/styles/`, `web/tests/`
- **Documentation**: `starlight_help/src/content/docs/`, `api_docs/`, `zerver/openapi/zulip.yaml`, `docs/production/`
- **Deployment**: `puppet/zulip/`, `tools/run-dev`, `scripts/setup/`

## Decisions made while generating tasks

Nobody was available to answer questions, so these choices were made here and should be reviewed together with plan.md "Decisions needing confirmation".

1. **Tests are included and travel with the code** (see **Tests** above) rather than being written first.
2. **The capped posting rule (FR-014) is built in User Story 1**, inside the function that posts new items, although its acceptance scenario is listed under User Story 4. A first release without the cap could flood a channel. User Story 4 only verifies it.
3. **Sending and storing conditional-request validators (FR-010) is also in User Story 1**, because it is part of the scheduled fetch itself.
4. **The credentials module and the single address setter are Foundational** (plan.md delivery step 2). User Story 5 adds the API parameters, storage on create and update, and the form; User Stories 3, 4 and 9 call the setter.
5. **User Story 7 follows User Story 6 in this file** (priority order), but depends only on User Story 2 and may be built directly after it, as plan.md delivery step 4 suggests.
6. **The realm setting and the feed tables use separate migrations.** data-model.md speaks of one migration; plan.md's delivery order lists the realm setting and the models as separate foundation steps, and the precedent for a group setting (`zerver/migrations/0656`–`0658` for `can_create_bots_group`) is a three-step add, backfill, alter sequence. Migration numbers are assigned at implementation time.
7. **Imported feeds need no new column.** R18 says an imported feed marks every current item as seen on its first fetch and posts nothing. A feed created by `POST /channel_feeds` is always fetched during creation, so "`ChannelFeed.last_fetch_at` is null" identifies a feed that has never been fetched and is used as that signal (T080).
8. **Help center file name.** `starlight_help/src/content/docs/channel-feed.mdx` already exists and documents the channel's message view. plan.md names the new article `channel-feeds.mdx`; tasks keep that name and T045 cross-links the two articles. Whether to rename is part of plan.md decision 10.
9. **The upstream RSS integration page** (plan.md decision 9) is outside this repository, so no task edits it; T085 and T092 record the follow-up.
10. **Organization-wide feed list** is served by `GET /channel_feeds` from User Story 1; User Story 8 adds only the settings section that shows it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the working environment and create the empty containers the feature's code and test data go in

- [X] T001 Confirm the development environment is provisioned (run `./tools/provision` if a tool reports it outdated) and read `.claude/rules/python.md`, `.claude/rules/frontend.md`, `.claude/rules/css.md`, `.claude/rules/testing.md`, `.claude/rules/api-changelog.md`, `.claude/rules/ui-testing.md`, `docs/subsystems/schema-migrations.md` and `docs/documentation/helpcenter.md` before writing code
- [X] T002 Create the package `zerver/lib/channel_feeds/` with an empty `zerver/lib/channel_feeds/__init__.py`
- [X] T003 [P] Add feed documents for tests under `zerver/tests/fixtures/channel_feeds/`: valid RSS 0.91, RSS 2.0, Atom 1.0, JSON Feed 1.0 and 1.1; a feed with 25 items; items with no `guid`/`id` and no link; items whose titles and summaries contain mention syntax, Markdown links, code fences, HTML and `javascript:` links; an HTML login page; and hostile documents (entity expansion, external entity, local file reference, nesting deeper than 64, more than 500 items)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, system bot, realm setting, tables, and the fetch, parse, render and credential code that every story uses (plan.md delivery steps 1 and 2). Nothing here is visible to users.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add server settings `CHANNEL_FEEDS_ENABLED`, `MAX_CHANNEL_FEEDS_PER_REALM` and `FEED_BOT` with the defaults in data-model.md "Server settings" to `zproject/default_settings.py`; add the Feed Bot to `INTERNAL_BOTS` and read the optional secret `channel_feeds_credentials_key` into `settings.CHANNEL_FEEDS_CREDENTIALS_KEY` in `zproject/computed_settings.py`; document the operator settings in `zproject/prod_settings_template.py`; generate the key for development only in `scripts/setup/generate_secrets.py` (R6, R7)
- [X] T005 Create the Feed Bot on existing servers: read how the most recently added internal bot was created on upgrade (`zerver/lib/server_initialization.py`, `create_if_missing_realm_internal_bots` in `zerver/lib/onboarding.py`), follow that precedent, and fall back to a data migration in `zerver/migrations/` only if there is none; test in `zerver/tests/test_channel_feeds.py` that `get_system_bot(settings.FEED_BOT, …)` resolves (R7 "Verify during implementation")
- [X] T006 Add the realm group setting defined by data-model.md `Realm.can_add_channel_feeds_group` (R12): field and `REALM_PERMISSION_GROUP_SETTINGS` entry in `zerver/models/realms.py`, migrations in `zerver/migrations/` following `0656`–`0658`, acceptance in `zerver/views/realm.py`, `realm_can_add_channel_feeds_group` in `zerver/lib/events.py` and `zerver/lib/event_types.py`, `PATCH /realm` and `POST /register` documentation in `zerver/openapi/zulip.yaml` with an `api_docs/unmerged.d/ZF-*.md` entry from `tools/create-api-changelog`, and tests in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py`
- [X] T007 Add the "Who can add feeds" control to the web app for the setting from T006, following `can_create_bots_group`: `web/src/state_data.ts`, `web/src/group_permission_settings.ts`, `web/src/settings_components.ts`, `web/src/settings_org.ts`, `web/src/server_events_dispatch.js`, `web/templates/settings/organization_permissions_admin.hbs`, with tests in `web/tests/settings_org.test.cjs` and `web/tests/dispatch.test.cjs` and the event fixture in `web/tests/lib/events.cjs`
- [X] T008 Create the four models in `zerver/models/channel_feeds.py`, export them from `zerver/models/__init__.py`, and add one migration in `zerver/migrations/` for them, with every field, index, constraint and on-delete rule exactly as data-model.md defines: `ChannelFeed.realm`, `ChannelFeed.stream`, `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.auth_type`, `ChannelFeed.needs_credentials`, `ChannelFeed.is_company_network`, `ChannelFeed.creator`, `ChannelFeed.date_created`, `ChannelFeed.paused`, `ChannelFeed.pause_reason`, `ChannelFeed.next_fetch_at`, `ChannelFeed.last_fetch_at`, `ChannelFeed.last_status`, `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_at`, `ChannelFeed.failure_notice_message_id`, `ChannelFeed.http_etag`, `ChannelFeed.http_last_modified`; `ChannelFeedCredential.channel_feed`, `ChannelFeedCredential.origin`, `ChannelFeedCredential.ciphertext`, `ChannelFeedCredential.nonce`, `ChannelFeedCredential.key_fingerprint`, `ChannelFeedCredential.date_updated`; `ChannelFeedItem.channel_feed`, `ChannelFeedItem.item_key`, `ChannelFeedItem.message_id`, `ChannelFeedItem.date_seen`; `UserFeedLinkSecret.user_profile`, `UserFeedLinkSecret.secret`, `UserFeedLinkSecret.date_updated`. Implement `ChannelFeed.to_api_dict()` as data-model.md "Serialization" and the public feed object in contracts/rest-api.md describe (no `url`, nothing from `ChannelFeedCredential`); test the serializer in `zerver/tests/test_channel_feeds.py`
- [X] T009 Add the audit log changes of data-model.md "RealmAuditLog": the nullable foreign key `RealmAuditLog.modified_channel_feed` and the five `AuditLogEventType` values (unused 950–959 block, R20) in `zerver/models/realm_audit_logs.py`, with the foreign key in the migration from T008
- [X] T010 [P] Add `zerver_channelfeed`, `zerver_channelfeeditem`, `zerver_channelfeedcredential` and `zerver_userfeedlinksecret` to `NON_EXPORTED_TABLES` in `zerver/lib/export.py`, and test in `zerver/tests/test_import_export.py` that an organization export contains no feed, credential or feed-link secret rows (R20; depends on T008)
- [X] T011 Implement address and header rules in `zerver/lib/channel_feeds/url_validation.py` (R4, R6): the stored-address validation of data-model.md `ChannelFeed.url` (the rejection message for an embedded username and password directs the user to the Authentication fields, FR-002); an origin helper returning `scheme://host:port`; resolution of a host with refusal unless every address is global unicast (FR-031); and header-token name and value validation (denylist and token pattern of R6, FR-028). Tests in a new `zerver/tests/test_channel_feed_fetch.py`
- [X] T012 Implement `zerver/lib/channel_feeds/credentials.py` (R6): AES-256-GCM encryption and decryption of the payload stored in data-model.md `ChannelFeedCredential.ciphertext` with `ChannelFeedCredential.nonce`, associated data and `ChannelFeedCredential.key_fingerprint` as defined there; a "key missing or changed, or decryption failed" result that callers turn into the `needs_credentials` status; and the only function that builds request headers, which adds credentials to a hop only when the hop's origin equals `ChannelFeedCredential.origin` (FR-027). Tests in `zerver/tests/test_channel_feed_fetch.py`, including a ciphertext moved to another feed or origin
- [X] T013 Implement `fetch_feed_document` in `zerver/lib/channel_feeds/fetch.py` (R4): an `OutgoingSession` subclass with role `channel_feed`; manual redirects (at most 5) with every hop validated by T011 and headers built by T012; a 10-second overall deadline; a 2 MB limit after decompression; conditional request headers from supplied validators; a typed result (status, final address, permanent-redirect hops, new validators, body or a failure category from the closed list in contracts/rest-api.md `last_status`); and no logging or returning of request headers. Tests with `responses` in `zerver/tests/test_channel_feed_fetch.py` covering each limit, a redirect to a non-public address, a cross-origin redirect with credentials, and a logging assertion that no header value appears in any log record (FR-010, FR-026, FR-031)
- [X] T014 Implement the parser in `zerver/lib/channel_feeds/parser.py` (R2): `defusedxml.ElementTree.iterparse` for RSS 0.9x/2.0 and Atom 1.0, `json` for JSON Feed 1.0/1.1, format chosen from the document, depth limit 64, item limit 500, and the item key stored in data-model.md `ChannelFeedItem.item_key` (type-tagged `guid`/`id`, else link, else title-and-date fingerprint, R9). Tests in `zerver/tests/test_channel_feed_fetch.py` over every fixture from T003, including each hostile document (FR-001, edge cases "Hostile feed documents" and "Items with no identifier and no link")
- [X] T015 Implement item rendering in `zerver/lib/channel_feeds/render.py` (R3): the item, overflow and topic formats of contracts/events.md "Messages posted by the Feed Bot"; one shared escaping helper for title, author and feed name; summary conversion with `convert_html_to_markdown`, truncation at 1,000 characters and the mention, code-fence and link-scheme neutralizer; resolution of data-model.md `ChannelFeed.topic_template` (`{feed}`, `{author}` with fallback to the feed name, `truncate_topic`); and the post-render check that falls back to fully escaped text if rendering reports any mention. Tests in `zerver/tests/test_channel_feed_fetch.py` asserting that no hostile fixture produces a mention, a disguised link target or a non-`http(s)` link (FR-012, FR-013)
- [X] T016 Create `zerver/lib/channel_feeds/access.py` with `check_channel_feeds_available(realm)` (server setting on and realm not on `Realm.PLAN_TYPE_LIMITED`, R11) and `user_can_add_channel_feeds(user)` (membership in the setting from T006), with tests in `zerver/tests/test_channel_feeds.py`
- [X] T017 Add `server_channel_feeds_enabled`, `server_channel_feeds_credentials_available` and `max_channel_feeds_per_realm` to the register response in `zerver/lib/events.py`, document them in `zerver/openapi/zulip.yaml` and the changelog file from T006, read them in `web/src/state_data.ts`, and test in `zerver/tests/test_events.py` (contracts/rest-api.md "`POST /register` additions"; depends on T004, T016)
- [X] T018 Start `zerver/actions/channel_feeds.py` with the single setter for data-model.md `ChannelFeed.url`: when the new address has a different origin it deletes the `ChannelFeedCredential` row and sets `ChannelFeed.needs_credentials`, and on any change it clears `ChannelFeed.http_etag` and `ChannelFeed.http_last_modified` (R6; FR-027). Tests in `zerver/tests/test_channel_feeds.py`

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Add a feed to a channel topic (Priority: P1) 🎯 MVP

**Goal**: A user in "Who can add feeds" previews a feed address, saves it for a channel and topic they may post in, sees the three newest items posted by the Feed Bot, and receives new items on the chosen interval.

**Independent Test**: With a test feed address, add a feed to a channel, confirm the preview, save, and verify that exactly three messages appear and that a newly published item appears within one polling interval (quickstart.md Scenario 1).

### Implementation for User Story 1

- [X] T019 [US1] Add to `zerver/lib/channel_feeds/access.py` (R7, R11): `access_channel_for_adding_feed(user, stream_id)` (content access, the user's own permission to post, and the channel's topic rules), `access_channel_feed_for_view(user, feed_id)` and `access_channel_feed_for_maintenance(user, feed_id)`, each evaluated at request time, never consulting data-model.md `ChannelFeed.creator`, and returning the same "Invalid feed ID" error for missing and invisible feeds. Tests in `zerver/tests/test_channel_feeds.py` (FR-004, FR-019, FR-021, FR-023)
- [X] T020 [US1] Add the `channel_feed` event (`add`, `update`, `remove`) of contracts/events.md to `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`, and a sender in `zerver/actions/channel_feeds.py` that uses `send_event_on_commit` to users with content access to the feed's channel at that moment plus realm administrators, with the public feed shape only (R13; FR-025)
- [X] T021 [US1] Implement the function in `zerver/actions/channel_feeds.py` that records and posts new items for a feed (R8, R9): for each item, insert the `ChannelFeedItem` row and send the Feed Bot message with `internal_send_stream_message` in one transaction, treating a conflict on the unique constraint of data-model.md `ChannelFeedItem.item_key` as "already seen"; post at most 10 item messages per fetch and one overflow message for the rest, which are recorded as seen (FR-014); a failure to post is reported as `cannot_post`. Tests in `zerver/tests/test_channel_feed_fetch.py`, including the 25-item fixture and a repeated run posting nothing (FR-012, SC-003)
- [X] T022 [US1] Implement `do_create_channel_feed` in `zerver/actions/channel_feeds.py`: validate data-model.md `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.topic_template` and `ChannelFeed.interval_minutes` (name and topic default to the feed title); enforce `settings.MAX_CHANNEL_FEEDS_PER_REALM` under a realm row lock; fetch with `fetch_feed_document` and fail if the address is not a feed; post the three newest items and record every other item as seen (FR-009); set `ChannelFeed.next_fetch_at`; write a `CHANNEL_FEED_CREATED` audit row with only the whitelisted `extra_data` of data-model.md "RealmAuditLog"; send the `add` event. Tests in `zerver/tests/test_channel_feeds.py` (FR-002, FR-005 for a private channel, FR-017, FR-055, FR-058)
- [X] T023 [US1] Add `channel_feed_preview_by_user` to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` and its `RateLimitedObject` subclass to `zerver/lib/rate_limiter.py`, following `RateLimitedSpectatorAttachmentAccessByFile` (R17; FR-047)
- [X] T024 [US1] Create `zerver/views/channel_feeds.py` with `typed_endpoint` views for `GET /channel_feeds`, `GET /channel_feeds/{feed_id}`, `POST /channel_feeds/preview` and `POST /channel_feeds` exactly as contracts/rest-api.md specifies (parameters without authentication and company-network fields, which User Stories 5 and 6 add), and route them in `zproject/urls.py`. Every view calls `check_channel_feeds_available` and the functions from T016 and T019 and no other permission code; the detail view adds `url` only after the maintainer check (FR-020); preview stores nothing, is rate limited by T023, and returns the not-a-feed shape with a 2,000-character plain-text excerpt (FR-006, FR-007). Tests in `zerver/tests/test_channel_feeds.py` for each acceptance scenario of User Story 1, including a guest, a member outside the setting, and a channel the caller cannot post in (FR-003, FR-004)
- [X] T025 [US1] Implement the scheduler `zerver/management/commands/deliver_channel_feed_fetches.py`, modelled on `deliver_scheduled_messages.py` (R8): select due feeds (data-model.md `ChannelFeed.next_fetch_at`, `ChannelFeed.paused`, active realm, feature enabled) with `select_for_update(skip_locked=True)`, advance `ChannelFeed.next_fetch_at` by `ChannelFeed.interval_minutes` plus per-feed jitter, and publish feed ids to the `channel_feed_fetches` queue; sleep when `CHANNEL_FEEDS_ENABLED` is false. Tests in `zerver/tests/test_channel_feed_fetch.py` (FR-010, FR-018, FR-058)
- [X] T026 [US1] Implement the queue worker `zerver/worker/channel_feeds.py` (`@assign_queue("channel_feed_fetches")`): discard the event when the feature is off or the feed is paused or gone; fetch with no database transaction open, sending data-model.md `ChannelFeed.http_etag` and `ChannelFeed.http_last_modified`; then store the new validators, `ChannelFeed.last_fetch_at` and `ChannelFeed.last_status`, and pass parsed items to the function from T021. Tests in `zerver/tests/test_channel_feed_fetch.py`, including a `304` response and a new item after creation (FR-010; depends on T021, T025)
- [X] T027 [US1] Run the scheduler and worker in every environment: add the scheduler to `tools/run-dev` and to `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` (with its log file in `puppet/zulip/templates/logrotate/zulip.template.erb`), and the worker to the queue list in `puppet/zulip/manifests/app_frontend_base.pp`
- [X] T028 [US1] Document the four endpoints from T024 and the `channel_feed` event from T020 in `zerver/openapi/zulip.yaml`, list the endpoints in `api_docs/include/rest-endpoints.md`, and describe them in the `api_docs/unmerged.d/ZF-*.md` file; run `./tools/test-backend zerver.tests.test_openapi` and `./tools/test-api` (FR-057)
- [X] T029 [P] [US1] Create the web data store `web/src/channel_feeds.ts`: load a channel's feeds on demand from `GET /json/channel_feeds`, apply `channel_feed` events, drop a channel's feeds when the user loses the channel, and expose permission helpers (may add feeds, may post in a channel) built on `web/src/settings_data.ts`; add the event schema to `web/src/server_event_types.ts` and dispatch in `web/src/server_events_dispatch.js`. Tests in a new `web/tests/channel_feeds.test.cjs` and in `web/tests/dispatch.test.cjs` with a fixture in `web/tests/lib/events.cjs` (R13)
- [X] T030 [US1] Build the Add feed form in `web/src/channel_feeds_ui.ts` with templates under `web/templates/channel_feeds/` and styles in `web/styles/`: address, name, channel picker listing only channels the user can access and post in (FR-004), topic, interval; a Preview button that renders the three returned items as messages or the status and excerpt as inert plain text; Save enabled only after a successful preview; the statement that the address will be visible to the channel's feed maintainers (FR-020); a warning when the same address is already posting to the same channel and topic; and clear errors for the feed limit and refused channels. Tests in `web/tests/channel_feeds.test.cjs`
- [X] T031 [US1] Add the "Add a feed" entry to the channel menu in `web/src/stream_popover.ts` and `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`, shown only when the feature is enabled and the user may add feeds, opening the form from T030 with that channel selected; cover the visibility condition in `web/tests/popover_menus_data.test.cjs` or `web/tests/channel_feeds.test.cjs`
- [X] T032 [US1] Check the form and menu entry with the visual-test skill against `.claude/rules/ui-testing.md` (light and dark themes, narrow widths, a long-string language, error states), fixing anything found in `web/src/channel_feeds_ui.ts` and its templates and styles
- [X] T033 [P] [US1] Write the help center article `starlight_help/src/content/docs/channel-feeds.mdx` covering adding and previewing a feed, add it to the sidebar configuration under `starlight_help/`, and link it from `starlight_help/src/content/docs/integrations-overview.mdx`

**Checkpoint**: User Story 1 is fully functional and testable independently

---

## Phase 4: User Story 2 - Follow any view in a feed reader (Priority: P1)

**Goal**: "Copy feed link" on any view gives a server-signed Atom or JSON Feed address that works without a session and always shows exactly what the linked user can see at the time of the request.

**Independent Test**: Copy the feed link for a topic and for the @-mentions view, fetch each without any login session, and verify the content matches what the same user sees in the app; then change the user's access and verify the content changes without the reader seeing an error (quickstart.md Scenario 2, steps 1–4 and 6).

### Implementation for User Story 2

- [X] T034 [US2] Create `zerver/actions/feed_links.py`: get-or-create of the row whose value is data-model.md `UserFeedLinkSecret.secret`, and `do_reset_user_feed_links` that replaces it, updates `UserFeedLinkSecret.date_updated` and writes a `USER_FEED_LINKS_RESET` audit row containing no secret. Tests in a new `zerver/tests/test_feed_links.py` (FR-042, FR-055)
- [X] T035 [US2] Create `zerver/lib/feed_links.py` with the canonical view and signature code of R14: parse a view path with the `parse_narrow_url` logic in `zerver/lib/url_decoding.py`; reduce terms to the canonical form (channel id, sorted direct-message user ids, normalized operators; `near`, `with` and `id` refused); sign `"v1" | realm id | user id | canonical terms` with HMAC-SHA256; verify with `hmac.compare_digest`, using a fixed dummy secret for unknown users; build the Atom and JSON addresses for a narrow. Tests in `zerver/tests/test_feed_links.py`: a signature fails for any other user, realm or view and survives a channel rename (FR-038, FR-039, FR-041)
- [X] T036 [US2] Add `feed_link_by_ip` and `feed_link_by_user` to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` with `RateLimitedObject` subclasses in `zerver/lib/rate_limiter.py` (R17; FR-047)
- [X] T037 [US2] Create `zerver/views/feed_links.py` with `POST /users/me/feed_links` and `POST /users/me/feed_links/reset` as in contracts/rest-api.md, routed in `zproject/urls.py`: the issuing view checks the feature is available and that the caller can open the narrow now (the same checks as fetching it) before signing, and returns `public_atom_url` and `public_json_url` as null (User Story 7 fills them). Document both in `zerver/openapi/zulip.yaml`, `api_docs/include/rest-endpoints.md` and the `api_docs/unmerged.d/ZF-*.md` file. Tests in `zerver/tests/test_feed_links.py`, including a private channel the caller cannot access and a refused narrow (FR-037, FR-039)
- [X] T038 [US2] Add feed content generation to `zerver/lib/feed_links.py` (R15): obtain the 50 newest messages with `fetch_messages` and `messages_for_ids` for the linked `UserProfile`; build entries with the fields of contracts/feed-links.md "Entry content" (never sender email, flags or reactions); return a valid feed with a single notice entry when the user can no longer read the view's channel; emit Atom with `django.utils.feedgenerator.Atom1Feed` and JSON Feed 1.1 with `json`. Tests in `zerver/tests/test_feed_links.py` for protected history, a guest with limited user visibility, a search view and a moved topic (FR-040, FR-041, FR-044)
- [X] T039 [US2] Add the public view for `feed/<path:view_path>.<format>` to `zerver/views/feed_links.py` and `zproject/urls.py`, outside the API prefix, following the normative processing order of contracts/feed-links.md: per-IP rate limit, feature availability, canonical view, signature and active user and realm, per-user rate limit, current access, and only then content; `GET` and `HEAD` only; one fixed 404 response, byte-for-byte identical for every failure in steps 2–4; 429 with `Retry-After`; and the success headers listed there for signed links. Unsigned requests receive the same 404 until User Story 7. Tests in `zerver/tests/test_feed_links.py` comparing the 404 bodies and headers for an unknown user, altered `sig`, altered `u`, altered path, malformed path, deactivated user, deactivated realm and feature off (FR-042, FR-043)
- [X] T040 [US2] Add response caching and validators to `zerver/lib/feed_links.py` (R16): a 300-second memcached entry through `zerver/lib/cache.py`, only for channel and channel-and-topic views, keyed by realm, canonical view, format and audience, with the `full-history` and `user:<id>` audiences chosen after this request's access decision; no response cache for any other view; `ETag` as a hash of the body, and `If-None-Match` honoured only after verification and the access decision. Tests in `zerver/tests/test_feed_links.py`: two users' mention feeds never share content, removal from a private channel takes effect on the next request despite a warm cache, an edit and a deletion appear within the cache lifetime, and a matching validator with a wrong signature still returns 404 (FR-040, FR-046, SC-006)
- [X] T041 [P] [US2] Create `web/src/feed_links.ts`: request links from `POST /json/users/me/feed_links` for the current narrow, copy the Atom address to the clipboard with the existing clipboard and feedback helpers, and offer the JSON address; hidden when the feature is disabled. Tests in a new `web/tests/feed_links.test.cjs`
- [X] T042 [US2] Add "Copy feed link" to every view menu, only for views the user can currently open (FR-037): the channel menu (`web/src/stream_popover.ts`, `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`), the topic menu (`web/src/topic_popover.ts`, `web/templates/popovers/left_sidebar/left_sidebar_topic_actions_popover.hbs`), the mentions, starred and other built-in views (`web/src/left_sidebar_navigation_area_popovers.ts` and its templates in `web/templates/popovers/left_sidebar/`), and direct message and search views (`web/src/message_view_header.ts`)
- [X] T043 [US2] Add Personal settings → Feeds with "Reset my feed links" (a confirmation, then `POST /json/users/me/feed_links/reset`): register the section in `web/src/settings_sections.ts` and `web/src/settings_panel_menu.ts`, add its template under `web/templates/settings/`, and handle the action in `web/src/feed_links.ts`; tests in `web/tests/feed_links.test.cjs`
- [X] T044 [US2] Check the menu entries and the settings section with the visual-test skill against `.claude/rules/ui-testing.md`, fixing anything found in `web/src/feed_links.ts` and the templates from T042 and T043
- [X] T045 [P] [US2] Write `starlight_help/src/content/docs/feed-links.mdx` (copying a link, formats, what a link shows, resetting links, the 5-minute freshness), add it to the sidebar configuration under `starlight_help/`, and cross-link it with `starlight_help/src/content/docs/channel-feeds.mdx` and `starlight_help/src/content/docs/channel-feed.mdx`

**Checkpoint**: User Stories 1 and 2 both work independently; this is the beta's P1 scope

---

## Phase 5: User Story 3 - Fix a noisy or broken feed without finding its creator (Priority: P2)

**Goal**: Anyone who can currently maintain a feed's channel can see, pause, resume, edit, move or delete its feeds; nothing is ever reposted.

**Independent Test**: As a channel subscriber who did not create a feed, pause it, change its topic and address, resume it, and verify that no previously posted item is posted again (quickstart.md Scenario 3).

### Implementation for User Story 3

- [X] T046 [US3] Add `check_can_change_feed_source(user, feed, changes)` to `zerver/lib/channel_feeds/access.py` (R11): changing data-model.md `ChannelFeed.url`, `ChannelFeed.stream` or `ChannelFeed.auth_type` requires the add-feeds setting; a channel change also requires `access_channel_for_adding_feed` for the destination; an administrator without content access to a private channel may change only `ChannelFeed.paused` or delete. Tests in `zerver/tests/test_channel_feeds.py` (FR-022, FR-023, FR-052)
- [X] T047 [US3] Implement `do_update_channel_feed` and `do_delete_channel_feed` in `zerver/actions/channel_feeds.py`: update the existing row so its `ChannelFeedItem` rows are kept (FR-024); change the address only through the setter from T018; set data-model.md `ChannelFeed.paused` and `ChannelFeed.pause_reason` for manual pause and resume, refusing resume for an archived channel or a feed that needs credentials; write `CHANNEL_FEED_UPDATED` (changed field names only) and `CHANNEL_FEED_DELETED` audit rows; and send `update`, `remove` and, for a channel move, the per-recipient `remove`/`add`/`update` events of contracts/events.md. Tests in `zerver/tests/test_channel_feeds.py`, including that an address change to another host serving the same items and a channel move repost nothing (SC-003, FR-025, FR-055)
- [X] T048 [US3] Add `PATCH /channel_feeds/{feed_id}` and `DELETE /channel_feeds/{feed_id}` to `zerver/views/channel_feeds.py` and `zproject/urls.py` as in contracts/rest-api.md, and the optional `feed_id` parameter to preview (requires the right to maintain that feed); document them in `zerver/openapi/zulip.yaml`, `api_docs/include/rest-endpoints.md` and the `api_docs/unmerged.d/ZF-*.md` file. Tests in `zerver/tests/test_channel_feeds.py` for each acceptance scenario of User Story 3: a subscriber who did not create the feed, a member outside the add-feeds setting, a guest, a non-subscriber of a public channel, and the creator after removal from a private channel (FR-021–FR-023)
- [X] T049 [US3] Build the channel feeds panel in `web/src/channel_feeds_ui.ts` with templates under `web/templates/channel_feeds/` and styles in `web/styles/`, opened from a "Feeds in this channel" entry in `web/src/stream_popover.ts`: list each feed's name, address host, topic, last fetch status, creator, paused state and authentication type (FR-019); offer pause, resume, edit and delete only to users who may maintain the feed, so guests see a read-only list; update live from the store in `web/src/channel_feeds.ts`. Tests in `web/tests/channel_feeds.test.cjs`
- [X] T050 [US3] Add the Edit feed form to `web/src/channel_feeds_ui.ts`, reusing the Add form from T030: load the detail shape (full address only when returned), disable address and channel for users who may not change them, require a successful preview before saving a changed address, and show the server's refusal reasons. Tests in `web/tests/channel_feeds.test.cjs`
- [X] T051 [US3] Check the panel and edit form with the visual-test skill against `.claude/rules/ui-testing.md` (empty list, long names and hosts, paused and failing rows, read-only guest view), fixing anything found in `web/src/channel_feeds_ui.ts` and its templates and styles
- [X] T052 [P] [US3] Add "Manage feeds in a channel" (who can do what, pausing, editing, moving, deleting) to `starlight_help/src/content/docs/channel-feeds.mdx`

**Checkpoint**: User Stories 1–3 work independently

---

## Phase 6: User Story 4 - Feeds keep flowing and report their own health (Priority: P2)

**Goal**: A feed outlives its creator's role and membership, tells the channel once when it starts failing, pauses itself after a week of failure, and resumes without duplicates.

**Independent Test**: Deactivate a feed's creator and verify new items keep arriving; make the source fail and verify one notice after three failures and an automatic pause after seven days (quickstart.md Scenario 4).

### Implementation for User Story 4

- [X] T053 [US4] Implement `zerver/lib/channel_feeds/health.py` (R10): the closed set of categories stored in data-model.md `ChannelFeed.last_status`, a translatable failure description for each, and the health notice and "paused" texts of contracts/events.md, built only from the escaped feed name, the address host and the category. Tests in `zerver/tests/test_channel_feed_fetch.py` asserting that no response text, credential or address path can appear (FR-015, FR-016)
- [X] T054 [US4] Add failure handling to the fetch result processing in `zerver/actions/channel_feeds.py` and `zerver/worker/channel_feeds.py`: maintain data-model.md `ChannelFeed.consecutive_failures` and `ChannelFeed.first_failure_at`; at the third consecutive failure send one notice to the feed's topic (the literal feed name if the template cannot be resolved) and store `ChannelFeed.failure_notice_message_id`; when the failure run reaches 7 days, set `ChannelFeed.paused` with `ChannelFeed.pause_reason` `FAILING` and edit the notice with `do_update_message`; clear the counters on success; treat `cannot_post` as a failure with nothing posted elsewhere; and send the `update` event only when the status category changes or the feed pauses. Tests in `zerver/tests/test_channel_feed_fetch.py` for acceptance scenarios 2–4 (FR-015, FR-018)
- [X] T055 [US4] Handle permanent redirects in `zerver/worker/channel_feeds.py`: when `fetch_feed_document` reports permanent-redirect hops, store the new location through the setter from T018 so credentials follow FR-027, and send the `update` event with the new `url_host`. Tests in `zerver/tests/test_channel_feed_fetch.py`, including a permanent redirect to another origin for a feed with credentials (FR-011)
- [X] T056 [US4] Pause feeds when their channel is archived, in `zerver/actions/streams.py`, by calling a function in `zerver/actions/channel_feeds.py` that sets data-model.md `ChannelFeed.pause_reason` `CHANNEL_ARCHIVED`; unarchiving does not resume them. Tests in `zerver/tests/test_channel_feeds.py`, including removal of the feed when the channel is deleted (FR-018; edge case "Feed's channel is archived or deleted")
- [X] T057 [US4] Add tests to `zerver/tests/test_channel_feed_fetch.py` that a feed keeps posting, and still reports `creator_id`, after its creator is deactivated, changes role and unsubscribes from the channel, and that the 25-item fixture yields 10 item messages and one "and 15 more" message (acceptance scenarios 1 and 5; FR-014, FR-017)
- [X] T058 [P] [US4] Show health in the panel: human-readable text for each `last_status` category and for each `pause_reason` in `web/src/channel_feeds_ui.ts` and its templates, updated live by `update` events; tests in `web/tests/channel_feeds.test.cjs`; add a "When a feed stops working" section to `starlight_help/src/content/docs/channel-feeds.mdx`

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - Private feeds with write-only credentials (Priority: P2)

**Goal**: Feeds can use Basic or Header token authentication; saved credentials are never shown, returned, logged or exported, and are only ever sent to the site they were entered for.

**Independent Test**: Add a feed with Basic credentials, inspect every place feed data appears and confirm the credentials appear nowhere; point the source at a redirect to another host and confirm that host receives no credentials (quickstart.md Scenario 5).

### Implementation for User Story 5

- [X] T059 [US5] Accept `auth_type`, `username`, `password`, `header_name` and `header_value` in preview, create and update in `zerver/views/channel_feeds.py` and `zerver/actions/channel_feeds.py`: store data-model.md `ChannelFeed.auth_type` and write the `ChannelFeedCredential` row (with `ChannelFeedCredential.origin` taken from the address being saved) only through `zerver/lib/channel_feeds/credentials.py`; refuse any authenticated save with an explanation when `settings.CHANNEL_FEEDS_CREDENTIALS_KEY` is unset (FR-029); validate header names and values with T011 (FR-028); delete the credential row when `ChannelFeed.auth_type` becomes `NONE`; keep credentials on an address change only if new ones are supplied in the same request; and report `has_credentials` in the feed object. Document the parameters in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/ZF-*.md` file. Tests in `zerver/tests/test_channel_feeds.py`
- [X] T060 [US5] Use saved credentials when fetching, in `zerver/worker/channel_feeds.py` and the preview view in `zerver/views/channel_feeds.py`: pass the feed's credential to `fetch_feed_document`; when the key is missing or changed or decryption fails, send nothing and record the `needs_credentials` status with data-model.md `ChannelFeed.needs_credentials` set; in preview with `feed_id`, use saved credentials only when no new ones are supplied and the previewed address has the origin in `ChannelFeedCredential.origin` (FR-008). Tests in `zerver/tests/test_channel_feed_fetch.py` and `zerver/tests/test_channel_feeds.py` (FR-027; edge case "Server credentials key lost or rotated")
- [X] T061 [US5] Add negative tests to `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_channel_feed_fetch.py` proving that a saved username, password, header name and header value appear in none of: list, detail, create and update responses; `channel_feed` events; audit rows; health notices; preview responses; captured log output; and the organization export (extend `zerver/tests/test_import_export.py`); and that a temporary redirect, a permanent redirect and an edit to another origin each deliver no credentials to the other site (FR-026, FR-027, SC-005)
- [X] T062 [US5] Add the Authentication section to the Add and Edit forms in `web/src/channel_feeds_ui.ts` and `web/templates/channel_feeds/`: type selector with the Basic and Header token fields; for a saved feed show only the type and "credentials are set", with entry of new values as the only way to replace them; a warning when credentials would be sent to an `http` address (FR-030); the reason authentication is unavailable when `server_channel_feeds_credentials_available` is false; and a "needs credentials" flag in the panel. Tests in `web/tests/channel_feeds.test.cjs`, then a visual-test pass
- [X] T063 [P] [US5] Document the credentials key for operators (how to create `channel_feeds_credentials_key`, what happens without it or after it changes) in `docs/production/settings.md` and `docs/production/securing-your-zulip-server.md`, and add "Feeds that require a login" to `starlight_help/src/content/docs/channel-feeds.mdx`

**Checkpoint**: User Stories 1–5 work independently

---

## Phase 8: User Story 6 - Feeds from the company network (Priority: P3)

**Goal**: On a self-hosted server whose operator has enabled and scoped it, organization administrators can mark a feed as being on the company network; nobody else can, and such fetches never reach the Zulip server itself, loopback or link-local addresses.

**Independent Test**: With the operator setting enabled, mark a feed as company-network as an administrator and verify it is fetched; verify the same request by a non-administrator, on a server where the operator has not enabled it, or to an address outside the permitted scope, is refused (quickstart.md Scenario 6).

**⚠️ Security-sensitive**: plan.md "Decisions needing confirmation" items 1 and 2 apply to this phase and need maintainer review.

### Implementation for User Story 6

- [X] T064 [US6] Add `CHANNEL_FEEDS_COMPANY_NETWORK_ENABLED` and `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES` (defaults in data-model.md "Server settings") to `zproject/default_settings.py` and `zproject/prod_settings_template.py`; add one capability function to `zerver/lib/channel_feeds/access.py` that is true only when the first is true, the list is non-empty and the server is not a multi-tenant hosted service, after verifying that `settings.CORPORATE_ENABLED` is the right existing switch (R5 "Verify during implementation"); expose it as `server_channel_feeds_company_network_enabled` in `zerver/lib/events.py`, `zerver/openapi/zulip.yaml` and `web/src/state_data.ts`. Tests in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_events.py` (FR-032, FR-053)
- [X] T065 [US6] Add company-network address rules to `zerver/lib/channel_feeds/url_validation.py` (R5): every resolved address must be inside an operator range, and loopback, link-local (including `169.254.169.254` and `fe80::/10`), unspecified and multicast addresses, addresses bound to the Zulip host, and configured Zulip service hosts are refused whatever the ranges say. Tests in `zerver/tests/test_channel_feed_fetch.py` (FR-035)
- [X] T066 [US6] Add the pinned-address path to `fetch_feed_document` in `zerver/lib/channel_feeds/fetch.py` for feeds with data-model.md `ChannelFeed.is_company_network` set (R5): no proxy; connect to the validated IP with the original host used for `Host` and TLS verification; repeat T065's checks on every redirect hop; fail the fetch if a hop leaves the permitted scope; never report a permanent redirect as an address change. Tests in `zerver/tests/test_channel_feed_fetch.py`, including a second DNS answer that differs from the first, and an unmarked feed whose redirect leads to a private address disclosing nothing (FR-031, FR-034, FR-035)
- [X] T067 [US6] Enforce who may use the mark in `zerver/lib/channel_feeds/access.py`, called from preview, create and update in `zerver/views/channel_feeds.py`: setting or clearing data-model.md `ChannelFeed.is_company_network`, and changing `ChannelFeed.url` or authentication of a marked feed, requires a realm administrator and the capability from T064, checked before any outbound request; write a `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` audit row; return `company_network_available` in the preview failure shape; and document `is_company_network` in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/ZF-*.md` file. Tests in `zerver/tests/test_channel_feeds.py` for acceptance scenarios 2, 3 and 5, asserting with `responses` that no request was made, and that a health notice for a marked feed contains no response content (FR-033, FR-034, FR-055)
- [X] T068 [US6] Add the company-network controls to the web app in `web/src/channel_feeds_ui.ts` and `web/templates/channel_feeds/`: offer "This feed is on our company network" after a failed preview only when the response says it is available; show a building icon beside marked feeds wherever feeds are listed, adding an icon under `web/icons/` only if no suitable one exists; disable address and authentication for non-administrators on marked feeds. Tests in `web/tests/channel_feeds.test.cjs`, then a visual-test pass (FR-036)
- [X] T069 [P] [US6] Document the two operator settings, their scope and their exclusions in `docs/production/settings.md` and `docs/production/securing-your-zulip-server.md`, and add "Feeds on your company network" to `starlight_help/src/content/docs/channel-feeds.mdx`

**Checkpoint**: User Stories 1–6 work independently

---

## Phase 9: User Story 7 - Open feeds for web-public channels (Priority: P3)

**Goal**: For a web-public channel or topic, "Copy feed link" also offers an unsigned link that returns exactly what a logged-out visitor can see, for as long as the channel stays web-public.

**Independent Test**: Fetch the open link for a web-public topic with no session and confirm content; make the channel non-web-public and confirm the link stops returning its messages on the next request (quickstart.md Scenario 2, step 5).

**Depends on**: User Story 2

### Implementation for User Story 7

- [X] T070 [US7] Serve unsigned requests in `zerver/views/feed_links.py` and `zerver/lib/feed_links.py` (R15, R16): require `realm.allow_web_public_streams_access()`, a channel or channel-and-topic view, and a channel that is web-public now; fetch with `user_profile=None, is_web_public_query=True` and the `channels:web-public` term; use the separate `web-public` cache audience, consulted only after this request's checks pass; send `Cache-Control: public, max-age=300`; return the fixed 404 otherwise. Tests in `zerver/tests/test_feed_links.py`: content equals the spectator view; a non-web-public channel and a nonexistent channel give identical responses; a channel that stops being web-public returns 404 on the next request with a warm cache; and a `full-history` entry is never served to an unsigned request (FR-045, FR-046)
- [X] T071 [US7] Return `public_atom_url` and `public_json_url` from `POST /users/me/feed_links` in `zerver/views/feed_links.py` only for a web-public channel or topic in a realm that allows web-public access, update `zerver/openapi/zulip.yaml`, and test in `zerver/tests/test_feed_links.py` that mentions, starred, direct message, search and non-web-public channel views return null
- [X] T072 [US7] Offer the open link in `web/src/feed_links.ts` and its template when the response contains one, labelled so the user understands that anyone can use it; tests in `web/tests/feed_links.test.cjs`; add "Open feed links for web-public channels" to `starlight_help/src/content/docs/feed-links.mdx`

**Checkpoint**: User Stories 1–7 work independently

---

## Phase 10: User Story 8 - Control who can add feeds and whether the feature is on (Priority: P3)

**Goal**: Administrators see and control every feed from Organization settings → Channel feeds; operators can turn the feature off; every management action leaves an audit record; usage is counted.

**Independent Test**: Restrict "Who can add feeds" to administrators and verify members can no longer add feeds or change feed addresses; turn the server setting off and verify no feeds are fetched or served (quickstart.md Scenario 7).

### Implementation for User Story 8

- [X] T073 [US8] Add Organization settings → Channel feeds: a new `web/src/settings_channel_feeds.ts` and `web/templates/settings/channel_feeds_admin.hbs`, registered in `web/src/settings_sections.ts`, `web/src/settings_panel_menu.ts`, `web/src/admin.ts` and `web/templates/settings/admin_tab.hbs`, listing every feed in the organization from `GET /json/channel_feeds` with channel, host, status, creator and company-network icon, an "Add a feed" button, and pause, resume, edit and delete actions (pause, resume and delete only for a private channel the administrator cannot access). Tests in a new `web/tests/settings_channel_feeds.test.cjs`, then a visual-test pass (FR-052)
- [X] T074 [US8] Hide every feature entry point in the web app when `server_channel_feeds_enabled` is false (menu entries, panel, both settings sections, the permission setting row), in `web/src/channel_feeds.ts`, `web/src/feed_links.ts` and `web/src/settings_org.ts`, with tests in `web/tests/channel_feeds.test.cjs` and `web/tests/feed_links.test.cjs`
- [X] T075 [US8] Add tests to `zerver/tests/test_channel_feeds.py`, `zerver/tests/test_channel_feed_fetch.py` and `zerver/tests/test_feed_links.py` for the governance rules: with the setting restricted to administrators a member cannot preview, add, or change a feed's address, channel or authentication but can still pause a feed in a channel they post in; with `CHANNEL_FEEDS_ENABLED` false, and for a realm on `Realm.PLAN_TYPE_LIMITED`, every management endpoint refuses without an outbound request, the scheduler and worker fetch nothing, and feed links return the fixed 404; an administrator lists every feed and is limited to pause, resume and delete in a private channel they cannot access (FR-003, FR-018, FR-052–FR-054)
- [X] T076 [US8] Add to `zerver/tests/test_audit_log.py` one test per event type (`CHANNEL_FEED_CREATED`, `CHANNEL_FEED_UPDATED`, `CHANNEL_FEED_DELETED`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `USER_FEED_LINKS_RESET`) asserting the acting user, `RealmAuditLog.modified_channel_feed`, and that `extra_data` holds only the whitelisted keys of data-model.md "RealmAuditLog" with no credential, secret or address beyond the host (FR-055)
- [X] T077 [US8] Add the counts of R20 to `analytics/lib/counts.py` — `channel_feed_items_posted::day`, `channel_feed_fetch_failures::day` (subgroup: failure category), `feed_link_requests::day` (subgroup: `cached` / `uncached`) and a daily count of feeds per realm — and record them with `do_increment_logging_stat` in `zerver/actions/channel_feeds.py` and `zerver/lib/feed_links.py`. Tests in `analytics/tests/test_counts.py` (FR-056)
- [X] T078 [P] [US8] Document governance: "Who can add feeds" in `starlight_help/src/content/docs/manage-permissions.mdx` and `starlight_help/src/content/docs/channel-feeds.mdx`, the administrator list in `starlight_help/src/content/docs/channel-feeds.mdx`, and `CHANNEL_FEEDS_ENABLED` and `MAX_CHANNEL_FEEDS_PER_REALM` in `docs/production/settings.md`

**Checkpoint**: All beta stories (1–8) work independently

---

## Phase 11: User Story 9 - Move feeds between organizations with OPML (Priority: P4)

**Goal**: Administrators export an organization's feeds as OPML without secrets and import an OPML file into another organization under all the rules for adding a feed by hand.

**Independent Test**: Export from one organization, import into another, and verify feeds are recreated against same-named channels; verify the file contains no secrets and that feeds needing credentials arrive paused awaiting them (quickstart.md Scenario 8, steps 1–3).

### Implementation for User Story 9

- [X] T079 [US9] Implement `zerver/lib/channel_feeds/opml.py` (R18): build OPML 2.0 with `xml.etree.ElementTree` using the attributes in contracts/rest-api.md `GET /channel_feeds/export`, reading no credential data; parse an uploaded file with `defusedxml` under the depth guard of T014, limited to 1 MB and 1,000 outlines, accepting both Zulip's attributes and a plain feed reader file. Add valid, third-party, oversized, deeply nested and entity-expanding OPML fixtures to `zerver/tests/fixtures/channel_feeds/`. Tests in `zerver/tests/test_channel_feeds.py` (FR-048, FR-050)
- [X] T080 [US9] Add an import path to `zerver/actions/channel_feeds.py` that reuses the creation function's permission, limit, address and channel checks with the importer as acting user but performs no inline fetch: data-model.md `ChannelFeed.is_company_network` is always false; an entry with an authentication type is created with `ChannelFeed.paused`, `ChannelFeed.pause_reason` `NEEDS_CREDENTIALS` and `ChannelFeed.needs_credentials` set; and the worker in `zerver/worker/channel_feeds.py` records every item as seen and posts nothing on the first fetch of a feed whose `ChannelFeed.last_fetch_at` is null. Tests in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_channel_feed_fetch.py` (FR-049; plan.md decision 7)
- [X] T081 [US9] Add `GET /channel_feeds/export` and `POST /channel_feeds/import` to `zerver/views/channel_feeds.py` and `zproject/urls.py` as in contracts/rest-api.md (administrators only; channel matching by name with `default_stream_id` for the rest; the created, needs-attention and skipped report; a generic error for rejected files), with `channel_feed_import_by_user` added to `zproject/default_settings.py` and `zerver/lib/rate_limiter.py`; document them in `zerver/openapi/zulip.yaml`, `api_docs/include/rest-endpoints.md` and the `api_docs/unmerged.d/ZF-*.md` file. Tests in `zerver/tests/test_channel_feeds.py` for each acceptance scenario of User Story 9, including that the export contains no username, password or token and that an entry for a channel the importer cannot post in is skipped (FR-047–FR-050)
- [X] T082 [US9] Add Export and Import controls to Organization settings → Channel feeds in `web/src/settings_channel_feeds.ts` and `web/templates/settings/channel_feeds_admin.hbs`: download the file; upload a file with a default-channel picker; show the created, needs-attention and skipped report. Tests in `web/tests/settings_channel_feeds.test.cjs`, a visual-test pass, and an "Export and import feeds" section in `starlight_help/src/content/docs/channel-feeds.mdx`

**Checkpoint**: User Stories 1–9 work independently

---

## Phase 12: User Story 10 - Replace the RSS script bot (Priority: P4)

**Goal**: A link opens the Add feed form pre-filled with the channel and topic of the organization's active RSS-script bot, and offers to deactivate that bot after saving.

**Independent Test**: In an organization with a bot that recently posted via the RSS integration, follow the link and verify the form opens pre-filled with that bot's channel and topic (quickstart.md Scenario 8, step 4).

### Implementation for User Story 10

- [X] T083 [US10] Add `GET /channel_feeds/rss_bot_suggestion` to `zerver/views/channel_feeds.py` and `zproject/urls.py` as in contracts/rest-api.md (R19): requires the add-feeds setting; finds the bot that most recently sent a channel message with the RSS integration's client in the last 30 days, among channels the caller can access; sets `can_deactivate_bot` from the existing bot permission checks. First confirm the client name the RSS script reports (R19 "Verify during implementation"). Document it in `zerver/openapi/zulip.yaml`, `api_docs/include/rest-endpoints.md` and the `api_docs/unmerged.d/ZF-*.md` file. Tests in `zerver/tests/test_channel_feeds.py`, including a bot older than 30 days and a channel the caller cannot access (FR-051)
- [X] T084 [US10] Add the web app route `#channel-feeds/replace-rss-bot` in `web/src/hashchange.ts` and `web/src/hash_parser.ts`, opening the Add form from `web/src/channel_feeds_ui.ts` pre-filled from the suggestion (or empty with an explanation when there is none) and, after a successful save, offering to deactivate the bot only when `can_deactivate_bot` is true. Tests in `web/tests/hashchange.test.cjs` and `web/tests/channel_feeds.test.cjs`
- [X] T085 [P] [US10] Add "Replace the RSS integration bot with a feed", linking to the route from T084, to `starlight_help/src/content/docs/channel-feeds.mdx` and link it from `starlight_help/src/content/docs/non-webhook-integrations.mdx`; record in that task's commit message that the link on the RSS integration page itself must be added in the `python-zulip-api` repository (plan.md decision 9)

**Checkpoint**: All user stories are independently functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature verification and the review material maintainers need

- [X] T086 Add query-count assertions to `zerver/tests/test_feed_links.py` (a cached channel feed request, an uncached one, a personal view) and `zerver/tests/test_channel_feed_fetch.py` (one scheduler pass over many due feeds) so that later changes cannot make either scale with the number of readers or feeds (FR-058, SC-009)
- [X] T087 Run `./tools/test-backend --coverage zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_fetch zerver.tests.test_feed_links` and close every uncovered line in `zerver/lib/channel_feeds/`, `zerver/lib/feed_links.py`, `zerver/actions/channel_feeds.py`, `zerver/actions/feed_links.py`, `zerver/views/channel_feeds.py`, `zerver/views/feed_links.py`, `zerver/worker/channel_feeds.py` and `zerver/management/commands/deliver_channel_feed_fetches.py`, using the fix-backend-coverage skill
- [X] T088 Run the full automated checks of quickstart.md "Automated checks" (`./tools/test-backend` for the listed modules, `./tools/test-js-with-node`, `./tools/test-api`, `./tools/lint`) and fix every failure in the file that causes it
- [X] T089 Walk through quickstart.md Scenarios 1–8 in the development environment, including the "Visual checks" section, and fix every difference between observed and expected results in the code named by the scenario
- [X] T090 Check all new user-facing strings in `web/templates/channel_feeds/`, `web/templates/settings/channel_feeds_admin.hbs` and `zerver/lib/channel_feeds/health.py` for translation tagging and for the wording rule of R20 ("Add a feed", "Feeds in this channel", "Copy feed link"; avoid a second meaning of "channel feed")
- [X] T091 Review the commit series against `AGENTS.md` "Commit Discipline" (each commit coherent, tested, and in plan.md's delivery order; no fix-up commits) with the git-rebase and commit-message skills, then run the self-review skill's checklist from `.claude/skills/self-review/SKILL.md`
- [X] T092 Draft the pull request description with the pr-description skill, listing the twelve items of plan.md "Decisions needing confirmation", the decisions at the top of `specs/001-channel-feeds/tasks.md`, and the upstream `python-zulip-api` follow-up, so that maintainers can confirm each before merging

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phases 3–12)**: All depend on Foundational phase completion; story-to-story dependencies are listed below
- **Polish (Phase 13)**: Depends on all stories that are to be shipped

### User Story Dependencies

```text
Foundational
 ├── US1 (P1) Add a feed ─┬── US3 (P2) Maintain
 │                        ├── US4 (P2) Health
 │                        ├── US5 (P2) Credentials
 │                        ├── US6 (P3) Company network
 │                        ├── US9 (P4) OPML ── needs US8's settings section for its UI (T082)
 │                        └── US10 (P4) Replace RSS bot
 ├── US2 (P1) Feed links ──── US7 (P3) Open links
 └── US8 (P3) Governance: needs US1; its tests cover whichever of US2, US3 and US6 are present
```

- **US1** and **US2** are independent of each other and can be built in parallel after Foundational.
- **US3**, **US4**, **US5** and **US6** each need only US1. Where two of them touch the same behaviour, the later one adds the combined test: T055 (US4) and T061 (US5) for credentials on a permanent redirect; T066 (US6) for no address rewrite on a marked feed; T050 (US3) and T062 (US5) for the edit form.
- **US7** needs only US2.
- **US8** needs US1; T075 and T076 assert rules whose code arrives with US2, US3 and US6, so those assertions are added when the corresponding story is present.
- **US9** needs US1 and, for its user interface only, US8 (T073). **US10** needs US1.

### Within Each User Story

- Access functions before actions; actions before views; views before OpenAPI documentation
- Server endpoints before the web code that calls them, except the web data store (T029) and link helper (T041), which can be written against the contracts
- Tests are written with the code they cover, in the same commit
- Visual checks after the interface they cover; help center text with or after it
- Story complete before moving to the next priority

### Parallel Opportunities

- Phase 1: T003 alongside T002
- Phase 2: T010 once T008 is done. T011–T015 are separate modules but share `zerver/tests/test_channel_feed_fetch.py`, so they are not marked [P]; they can still be divided between people who agree to use separate test classes
- After Foundational: US1 and US2 in parallel
- Within a story: the tasks marked [P] (web data store or link helper, help center and production documentation) alongside the server tasks
- After US1: US3, US4, US5 and US6 by different people, with care in the shared files `zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py` and `web/src/channel_feeds_ui.ts`

---

## Parallel Example: User Story 1

```bash
# Once T019–T022 define the server behaviour, these can proceed together:
Task: "T029 Create the web data store web/src/channel_feeds.ts"
Task: "T033 Write the help center article starlight_help/src/content/docs/channel-feeds.mdx"
Task: "T024 Create zerver/views/channel_feeds.py with the list, detail, preview and create views"
```

## Parallel Example: User Stories 1 and 2

```bash
# After Phase 2, two people can start at once:
Task: "T019 Add access functions to zerver/lib/channel_feeds/access.py"      # US1
Task: "T034 Create zerver/actions/feed_links.py"                              # US2
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md Scenario 1
5. Demo behind the server setting if ready

User Story 1 alone already includes untrusted-content handling (T015), public-address-only fetching (T011, T013), the per-fetch cap (T021) and the feed limit (T022), so it is safe to run. It has no way to edit or pause a feed; ship it to users only together with User Story 3.

### Incremental Delivery

1. Setup + Foundational → foundation ready, nothing user-visible
2. US1 → validate → US2 → validate: **P1 scope**
3. US3, US4, US5 → validate each: **P2 scope**
4. US6, US7, US8 → validate each: **beta scope complete** (spec.md "Phasing")
5. US9, US10 → validate each: **GA scope**
6. Polish

Each story adds value without breaking previous stories, and each commit follows plan.md "Delivery order".

### Parallel Team Strategy

With several developers:

1. Everyone completes Setup and Foundational together
2. Developer A: US1, then US3 and US4. Developer B: US2, then US7
3. After US1: Developer C: US5; Developer D: US6 (security review in parallel)
4. US8 once US1–US3 and US6 are in; US9 and US10 last

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- data-model.md is the source for field types and constraints; tasks cite fields and do not restate them
- Migration numbers, the `ZF-*` changelog file name and the new help center sidebar entries are fixed at implementation time
- Items marked "Verify during implementation" in research.md are assigned to T005 (internal bot precedent), T064 (`CORPORATE_ENABLED`) and T083 (RSS client name)
- Security-sensitive tasks needing maintainer review: T011–T013, T019, T035, T039, T040, T046, T059–T061, T064–T067, T070
- Commit after each task or logical group, following `AGENTS.md` "Commit Discipline"; do not use `--skip-provision-check`
- Stop at any checkpoint to validate the story independently

## Decisions made during implementation

Nobody was available to answer questions, so these choices were made while implementing and should be reviewed with the decisions above.

1. **No new `RateLimitedObject` subclasses (T036, T024, T081).** `RateLimitedUser` and `rate_limit_request_by_ip` already take a domain, so the four new rules (`feed_link_by_ip`, `feed_link_by_user`, `channel_feed_preview_by_user`, `channel_feed_import_by_user`) are entries in `DEFAULT_RATE_LIMITING_RULES` only.
2. **The Feed Bot reaches existing servers through a data migration** (`0823_create_feed_bot`), because there is no precedent for adding a system bot on upgrade (T005). In the development and test databases it is created after the other users, so that user IDs recorded in existing fixtures stay valid.
3. **Feed text is made inert with HTML character references**, not backslashes (R3): Zulip Markdown has no backslash escaping. A check of the rendered message for mentions remains as a second line of defence.
4. **Links whose text reads as a different address than their target show the target instead** (FR-013 "disguise link targets"), in summaries and titles.
5. **The queue worker module is `zerver/worker/channel_feed_fetches.py`**, not `channel_feeds.py`, because workers are loaded by queue name.
6. **Failure counts use short subgroup names** (`credentials`, `redirects`) for the two statuses longer than the 16 characters `RealmCount.subgroup` allows; the status strings in the API are unchanged.
7. **The self link inside a feed omits `u` and `sig`**, so that content shared between readers never contains one reader's signature.
8. **A signed feed link whose channel the user can no longer read returns the notice entry even if the user could still see their own old messages there in the app**; all other views are simply evaluated with the user's current access.
9. **Shared prepared content also requires that the reader can see all users** (not only "not a guest" and full history, R16), because sender names differ for readers with limited user visibility; the reader's language is part of the key.
10. **"Copy feed link" for direct message, search and mention views is in the gear menu**, and for starred messages in the left sidebar menu, since those views have no menu of their own.
11. **`GET /channel_feeds/export` is listed in `pending_endpoints` in `zerver/tests/test_openapi.py`** rather than documented in `zulip.yaml`: it returns an OPML file, and the API documentation tooling only describes JSON responses.
12. **No log rotation entry was added for the scheduler**, which writes to the shared server log like the other `deliver_*` commands.
13. **Audit-log tests live in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_feed_links.py`** (T076), next to the actions they exercise.
14. **No entry was added to `zerver/lib/markdown/help_settings_links.py`**: nothing rendered by that legacy system links to the new settings sections; the help center uses `SettingsSteps.astro`.
15. **Not changed, for product review:** a 401 response is an ordinary failure and does not pause the feed (T060); a feed that cannot post pauses after 7 days without a notice, since the notice could not be posted either (T054); a permanent redirect followed by a temporary one stores the first hop's target; changing an organization's plan updates `server_channel_feeds_enabled` on the server but the web app picks it up on reload, as it does for `zulip_plan_is_not_limited`.
16. **Visual checks (T032, T044, T051, T089) were run with Puppeteer against the test server**, not the development server, whose database is shared with other checkouts on this machine. Light and dark themes at 1400 and 480 pixels, as administrator, member and guest. Not exercised in a browser: a real fetch from the Internet (the machine has no network; previews used fixture responses), the company-network checkbox on the edit form, the RSS-bot prefill and deactivation offer, right-to-left languages and tablet widths. Quickstart scenarios that need those are covered by automated tests only.
17. **T091: the work is left uncommitted, as the request required**, so there is no commit series to review; the self-review checklist was run on the working tree. The commits should follow plan.md's delivery order when they are made.
18. **T092: the pull request description draft is `specs/001-channel-feeds/pr-description.md`.**
19. **Importing an OPML entry with an unknown authentication type adds the feed paused and waiting for credentials**, like one with a known type, rather than skipping it.
