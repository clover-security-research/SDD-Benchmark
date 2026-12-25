# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (cited as R1–R18), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan and `AGENTS.md` require tests for all server changes, and success criteria SC-004 to SC-006 are defined by tests.

**Organization**: Tasks are grouped by user story, in priority order, so that each story can be implemented and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighboring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1–US7)

## Rules for every task

- **Commits**: Follow the commit sequence in [plan.md](plan.md#commit-sequence). A task is not necessarily a commit: tests and API documentation go in the same commit as the behavior they cover, even where they are separate tasks here. Every commit passes `./tools/lint` and the relevant tests.
- **Writing tests first**: Within a story, write the listed tests before the implementation they cover and see them fail.
- **API changes**: Any task that changes `zerver/openapi/zulip.yaml` also runs `tools/create-api-changelog`, fills in the generated file in `api_docs/unmerged.d/`, and uses its placeholder in **Changes** notes. New endpoints are also listed in `api_docs/include/rest-endpoints.md`.
- **Tests work offline**: Use `responses`, `time_machine` and local sockets; never a real external site.
- **Secrets**: Log the feed ID only. Never log or return an address, a credential, a signature or `str(e)` from a fetch.
- **Web changes**: Check with the `visual-test` skill and `.claude/rules/ui-testing.md` (dark theme, narrow window, long names, translated text). Translate all user-facing text.

## Decisions made while writing the tasks

Nobody was available to answer questions. These fill gaps in the design documents and should be reviewed with the plan's [review list](plan.md#review-before-merging).

1. **Where feed listing lands**: `GET /channel_feeds` and the serializer are built in US1, because the organization page needs them. The channel's **Feeds** tab is built in US2, and detailed health in US5.
2. **Permanent redirect**: The items in the response that causes an address update already come from the new address. The `catch_up_before` rule is therefore applied to that same check, so that new identifiers there do not cause reposts (FR-024).
3. **Reset my feed links** is placed in **Settings → Account & privacy**, beside the API key, because it is a per-user security action.
4. **Feature switch during development**: `CHANNEL_FEEDS_ENABLED` is `False` in `zproject/default_settings.py` until T092, but `True` in `zproject/dev_settings.py` and `zproject/test_settings.py`.
5. **Beta gate**: Checks that cover several beta stories have their own phase before US7, since US7 ships at GA.

## Decisions made during implementation

Nobody was available to answer questions. These should be reviewed together with the decisions above.

### Differences from the tasks and design documents

1. **Extra modules**: `zerver/lib/channel_feeds/address.py` (parsing and classifying addresses) and `zerver/lib/channel_feeds/preview_limit.py` (limit on simultaneous fetches in requests) are separate files.
2. **Feature switch**: Since `CHANNEL_FEEDS_ENABLED` is now `True` by default (T092), the overrides in the development and test settings were removed. The test encryption key is in `zproject/test_extra_settings.py`.
3. **API changelog**: The feature uses one changelog file and one placeholder, `ZF-83c5f0`.
4. **Analytics**: Failure causes are recorded as numbers, because subgroups have a maximum length. The names of some counts differ from the design; see `analytics/lib/counts.py`.
5. **Default topic**: If no topic is entered, the feed's title is used as literal text, so that braces in it are not placeholders.
6. **Feed link paths** have a form for the empty topic, so that it can't be confused with a missing one.
7. **Logging**: nginx leaves signed links out of its logs with a `map`, and uWSGI logs a separate variable without the signature.
8. **API documentation**: The generated `curl` examples use `--form-string` for text sent along with a file.
9. **Credential warning**: The warning about unencrypted addresses is only shown when it applies.
10. **Private address check**: The browser has its own copy of the check for whether an address looks private, for immediate feedback. The server's decision is the one that counts.

### Interface choices for design review

11. A feed link is shown in a dialog, with a button to copy it, instead of being copied directly, because creating it needs a request to the server.
12. The view options button appears both in the message view header and beside the search box. The combined feed offers a feed link, too.
13. The "created by" column is hidden on narrow windows.

### Known limits

14. SC-002 is met when checks are spread out, as they normally are. It is not met if all 1,000 feeds of a single organization are due at the same moment, as after a long outage: see "Load test" in [quickstart.md](quickstart.md). Raising `MAX_IN_FLIGHT_PER_REALM` shortens this, at the cost of fairness between organizations.

### For the named reviewers

- **Security**: T012, T056–T061 and T071, and the topics marked for security in the plan's [review list](plan.md#review-before-merging).
- **Design**: items 11–13, and the new button in the header.
- **Product**: item 14, and the topics marked for product in the plan.
- **API maintainers**: events that say "refetch" (R13).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, secret and fixtures that later work uses

- [X] T001 Add `CHANNEL_FEEDS_ENABLED` (`False` for now), `CHANNEL_FEEDS_APPROVED_NETWORKS`, `CHANNEL_FEEDS_DENIED_NETWORKS`, `MAX_CHANNEL_FEEDS_PER_REALM` and `FEED_BOT` to `zproject/default_settings.py`, with the defaults in `contracts/rest-api.md` "Server settings"; set `CHANNEL_FEEDS_ENABLED = True` in `zproject/dev_settings.py` and `zproject/test_settings.py`; document the operator settings as comments in `zproject/prod_settings_template.py`
- [X] T002 Generate the `channel_feeds_encryption_key` secret (a Fernet key) in `scripts/setup/generate_secrets.py`, for development and production, without replacing an existing value; read it in `zproject/computed_settings.py`; set a fixed test key in `zproject/test_extra_settings.py`
- [X] T003 [P] Create fixtures in `zerver/tests/fixtures/channel_feeds/`: `rss20.xml` (20 items), `rss091.xml`, `atom10.xml`, `jsonfeed10.json`, `jsonfeed11.json`, `malformed_rss.xml`, `undated.xml`, `no_identifiers.xml`, `new_guids.xml` (same items as `rss20.xml` with other `guid`s), `entity_expansion.xml`, `external_entity.xml`, `login_page.html`, and `hostile.xml` as described in `quickstart.md` scenario 2

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared code, data model, permission and Feed Bot (plan phase A)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Extract the message-fetching block of `get_messages_backend` in `zerver/views/message_fetch.py` (`clean_narrow_for_message_fetch`, `fetch_messages`, `messages_for_ids`, in its `REPEATABLE READ` transaction) into one shared function in `zerver/lib/narrow.py`, with no change in behavior; confirm with `zerver.tests.test_message_fetch` (R11)
- [X] T005 [P] Move `relative_to_full_url`, `fix_spoilers_in_html` and the inline-image helpers they need from `zerver/lib/email_notifications.py` to a new `zerver/lib/message_html.py`; move only, updating imports and `zerver/tests/test_email_notifications.py`
- [X] T006 Add `realm_channel_feeds_available(realm)` in `zerver/lib/channel_feeds/access.py` (create the package `zerver/lib/channel_feeds/`), true when `CHANNEL_FEEDS_ENABLED` is on and the plan is self-hosted, Standard or Plus (FR-053); expose it as `realm_channel_feeds_available` in `/register` through `zerver/lib/events.py`, `zerver/openapi/zulip.yaml`, `web/src/state_data.ts` and `web/tests/lib/example_realm.cjs`; test each plan type in `zerver/tests/test_channel_feeds.py`
- [X] T007 Add the setting `Realm.can_add_channel_feeds_group` in `zerver/models/realms.py`, following the canonical definition in `data-model.md` `Realm.can_add_channel_feeds_group`, with three migrations at the next free numbers in `zerver/migrations/` (add nullable, backfill in batches, make non-null; pattern `0764`–`0766`); set the default in `zerver/actions/create_realm.py` if other group settings are set there
- [X] T008 Expose `can_add_channel_feeds_group` through `zerver/views/realm.py`, `zerver/lib/event_types.py` and `zerver/openapi/zulip.yaml`; add `UserProfile.can_add_channel_feeds()` in `zerver/models/users.py`, which refuses guests even when a custom group contains them; test in `zerver/tests/test_channel_feeds.py`, `zerver/tests/test_events.py` and `zerver/tests/test_home.py` (FR-003)
- [X] T009 [P] Add **Who can add feeds** to organization permissions in `web/src/group_permission_settings.ts`, `web/src/settings_components.ts`, `web/src/settings_config.ts`, `web/src/settings_data.ts` (`user_can_add_channel_feeds`), `web/src/settings_org.ts`, `web/src/server_events_dispatch.js`, `web/src/state_data.ts` and `web/templates/settings/organization_permissions_admin.hbs`; update `web/tests/dispatch.test.cjs`, `web/tests/settings_data.test.cjs` and the `web/tests/lib/` examples (depends on T008)
- [X] T010 Create `zerver/lib/feed_bot.py` with `get_or_create_feed_bot(realm)` and `is_feed_bot(user)` (is a bot, reserved address **and** no owner), as in R1; add the bot to `DISABLED_REALM_INTERNAL_BOTS` in `zproject/computed_settings.py`; reserve its address in `zerver/forms.py`, `zerver/lib/email_validation.py` and `zerver/actions/bots.py` / bot creation; make concurrent first use create only one bot
- [X] T011 Exempt the Feed Bot in `check_stream_access_based_on_can_send_message_group`, `access_stream_for_send_message` and `check_for_can_create_topic_group_violation` in `zerver/lib/streams.py`, only after the same-realm and archived-channel checks (R1)
- [X] T012 Refuse all administration of the Feed Bot: make `can_admin_user` in `zerver/models/users.py` return false for it, and audit every bot and user management path (API key, owner, role, name, avatar, deactivation, subscriptions removal by others) in `zerver/views/users.py`, `zerver/views/streams.py` and `zerver/lib/users.py`; set `is_system_bot` in `zerver/lib/users.py` and a static avatar in `zerver/lib/avatar.py`
- [X] T013 Test the Feed Bot in `zerver/tests/test_channel_feeds.py`: created once and lazily; posts in announcement-only and private channels of its own organization only; refused in archived channels and other organizations; an owner or administrator cannot read its key, regenerate it, rename, reassign, demote or deactivate it; a user cannot register its address
- [X] T014 Create `ChannelFeed`, `ChannelFeedItem` and `FeedLinkSecret` in `zerver/models/channel_feeds.py`, exported from `zerver/models/__init__.py`, with one migration in `zerver/migrations/` that also creates the constraints and indexes in `data-model.md`. Follow the canonical field definitions exactly:
  - Ownership and naming: `data-model.md` `ChannelFeed.realm`, `data-model.md` `ChannelFeed.stream`, `data-model.md` `ChannelFeed.creator`, `data-model.md` `ChannelFeed.date_created`, `data-model.md` `ChannelFeed.name`, `data-model.md` `ChannelFeed.topic_template`, `data-model.md` `ChannelFeed.interval_minutes`
  - Address and authentication: `data-model.md` `ChannelFeed.url`, `data-model.md` `ChannelFeed.encrypted_url`, `data-model.md` `ChannelFeed.host`, `data-model.md` `ChannelFeed.is_private_url`, `data-model.md` `ChannelFeed.auth_type`, `data-model.md` `ChannelFeed.auth_header_name`, `data-model.md` `ChannelFeed.encrypted_credentials`, `data-model.md` `ChannelFeed.on_company_network`
  - Scheduling: `data-model.md` `ChannelFeed.pause_reason`, `data-model.md` `ChannelFeed.fetch_generation`, `data-model.md` `ChannelFeed.next_check_at`, `data-model.md` `ChannelFeed.etag`, `data-model.md` `ChannelFeed.last_modified`, `data-model.md` `ChannelFeed.last_checked_at`, `data-model.md` `ChannelFeed.last_success_at`, `data-model.md` `ChannelFeed.catch_up_before`
  - Health: `data-model.md` `ChannelFeed.consecutive_failures`, `data-model.md` `ChannelFeed.failing_since`, `data-model.md` `ChannelFeed.last_error`, `data-model.md` `ChannelFeed.last_http_status`, `data-model.md` `ChannelFeed.failure_notice_message_id`
  - Items: `data-model.md` `ChannelFeedItem.feed`, `data-model.md` `ChannelFeedItem.identifier_hash`, `data-model.md` `ChannelFeedItem.first_seen_at`, `data-model.md` `ChannelFeedItem.message_id`
  - Link secrets: `data-model.md` `FeedLinkSecret.user_profile`, `data-model.md` `FeedLinkSecret.secret`
- [X] T015 [P] Add the seven audit log event types to `zerver/models/realm_audit_logs.py`, using the values in `data-model.md` `AuditLogEventType`
- [X] T016 Add the three tables to `NON_EXPORTED_TABLES` in `zerver/lib/export.py`; test in `zerver/tests/test_import_export.py` that an organization export contains no row from them and that an organization with a Feed Bot exports and imports correctly (FR-050) (depends on T014)
- [X] T017 Create `zerver/lib/channel_feeds/crypto.py`: Fernet encryption of credentials and private addresses, with the site stored inside the credentials (`data-model.md` `ChannelFeed.encrypted_credentials`, `data-model.md` `ChannelFeed.encrypted_url`); a value class with a redacted `repr` and `str`; `same_site()` comparing scheme, host and effective port; distinct errors for a missing and a wrong key (R8); test in `zerver/tests/test_channel_feeds_fetch.py`

**Checkpoint**: Foundation ready. US1 and US3 can now proceed in parallel

---

## Phase 3: User Story 1 - Add a feed to a channel topic (Priority: P1) 🎯 MVP

**Goal**: A permitted user previews a feed and saves it, and new items arrive in the topic as safe Feed Bot messages, once each.

**Independent Test**: `quickstart.md` scenarios 1 and 2: three items appear after saving, and a newly published item is the only one posted at the next check.

### Tests for User Story 1 ⚠️

- [X] T018 [P] [US1] Write fetcher tests in `zerver/tests/test_channel_feeds_fetch.py`: a local server sending headers, then body, one byte at a time ends at 10 s in total; a gzip expanding to 1 GB stops at 2 MB; 5 redirects pass and 6 fail; 304; credentials reach only their own site across redirects and never on secure to insecure; a Smokescreen refusal gives "address not allowed" with no content; error values never contain the URL
- [X] T019 [P] [US1] Write parser tests in `zerver/tests/test_channel_feeds_fetch.py` over the T003 fixtures: each format, identity order `guid`/`id` → link → fingerprint, dates, "newest" ordering, malformed input accepted, HTML rejected, entity expansion and external entities inert, item and nesting limits
- [X] T020 [P] [US1] Write formatter tests in `zerver/tests/test_channel_feeds.py` that assert on rendered HTML, notification flags and message type for `hostile.xml`; the layouts in `contracts/messages-and-opml.md`; truncation inside links, lists and code; topic fallbacks
- [X] T021 [P] [US1] Write API tests in `zerver/tests/test_channel_feeds.py` for list, preview and create: every row of the permission table in `contracts/rest-api.md` that applies, guests in custom groups, announcement-only and private channels, topic policy, feed cap, rate limits, missing encryption key, preview posts nothing, excerpt rules, no secret in any response, event or audit row
- [X] T022 [P] [US1] Write worker tests in `zerver/tests/test_channel_feeds.py`: first check posts 3 of 20; one new item posts once; 15 new items post the 10 newest plus "and 5 more"; crash between insert and send rolls back; result with an old `fetch_generation` is discarded; feature off, plan off and archived channel are skipped; two concurrent checks post once (`TransactionTestCase`)

### Implementation for User Story 1

- [X] T023 [US1] Implement `fetch_feed` in `zerver/lib/channel_feeds/fetch.py` as in R4: `ChannelFeedSession(OutgoingSession)`, own redirect loop with a per-hop credential check against the encrypted site, one deadline for all hops enforced by shutting down the socket, bounded `zlib` decompression, conditional headers, detection of proxy refusals, and the leading run of permanent redirects. Return error codes from `data-model.md` `ChannelFeed.last_error` and raise `from None`. Import nothing that uses the database
- [X] T024 [P] [US1] Implement `zerver/lib/channel_feeds/parse.py` for RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 with the parser settings, limits, date rules and ordering in R6; produce the hash defined by `data-model.md` `ChannelFeedItem.identifier_hash`
- [X] T025 [P] [US1] Implement `zerver/lib/channel_feeds/format.py` as in R7 and `contracts/messages-and-opml.md`: item message, topic from template, "and N more" message, fenced excerpt; subclass `ZulipMarkdownConverter` from `zerver/lib/markdown/from_html.py`; add zero-width breaks on the *final* text
- [X] T026 [US1] Add to `zerver/lib/channel_feeds/access.py` the rules for listing, adding and destination channels in `contracts/rest-api.md` "Permissions", always checked against the acting person, plus one function returning the users who can list a channel's feeds, shared by `GET` and events
- [X] T027 [US1] Create `zerver/actions/channel_feeds.py` with address handling: move user information into Basic authentication, classify private addresses with the rule in `data-model.md` "Private classification" (`data-model.md` `ChannelFeed.is_private_url`), store either `data-model.md` `ChannelFeed.url` or `data-model.md` `ChannelFeed.encrypted_url`, set `data-model.md` `ChannelFeed.host`, and validate `data-model.md` `ChannelFeed.auth_header_name` and header values with the list in `contracts/rest-api.md`
- [X] T028 [US1] Add `do_create_channel_feed` to `zerver/actions/channel_feeds.py`: enforce `MAX_CHANNEL_FEEDS_PER_REALM` under a lock on the realm row, validate `data-model.md` `ChannelFeed.name`, `data-model.md` `ChannelFeed.topic_template` and `data-model.md` `ChannelFeed.interval_minutes`, create and, for a private channel, subscribe the Feed Bot, write the audit log entry, and send the event on commit
- [X] T029 [US1] Add `record_feed_check` to `zerver/actions/channel_feeds.py`: in one transaction lock the feed, compare `data-model.md` `ChannelFeed.fetch_generation`, insert unseen items, apply rules 1 and 3 of `data-model.md` "Rules for one successful check", send messages, and save conditional state (`data-model.md` `ChannelFeed.etag`, `data-model.md` `ChannelFeed.last_modified`) and health. Inspect the rendering result from `check_message` before sending; on any mention or non-web link, send the code-block form (R3, R7)
- [X] T030 [US1] Add the `channel_feeds` refetch event to `zerver/lib/event_types.py`, `zerver/lib/event_schema.py`, `zerver/lib/events.py` and the `/events` documentation in `zerver/openapi/zulip.yaml`; test its audience in `zerver/tests/test_events.py` (R13)
- [X] T031 [US1] Create `zerver/views/channel_feeds.py` with the single feed serializer (it takes no decrypted value) and `GET /channel_feeds`, `POST /channel_feeds` and `POST /channel_feeds/preview` as in `contracts/rest-api.md`, routed in `zproject/urls.py`. Preview calls the same `fetch_feed` and formatter as the worker
- [X] T032 [US1] Add `channel_feed_fetch_by_user` and `channel_feed_fetch_by_realm` to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` and `zerver/lib/rate_limiter.py`, and a Redis limit of 2 simultaneous previews per server that is released on every exit and expires if a process dies (R14); apply all three in `zerver/views/channel_feeds.py`
- [X] T033 [US1] Create `zerver/management/commands/process_channel_feeds.py` as in R2: claim with `FOR UPDATE SKIP LOCKED` only when a thread is free, at most 8 in flight per organization, 32 threads doing network I/O only, poll every 5 seconds; parse and record on the main thread, with one feed's error never stopping others
- [X] T034 [US1] Apply permanent redirects in `record_feed_check` in `zerver/actions/channel_feeds.py` only after a successful parse, following "Rules for changing an address" in `data-model.md`; keep a private address private; apply `data-model.md` `ChannelFeed.catch_up_before` to this same check (decision 2 above); test same-site and other-site moves
- [X] T035 [US1] Run the worker wherever such processes are listed: `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `scripts/restart-server`, `scripts/stop-server`, `tools/run-dev`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `puppet/kandra/files/process_exporter.yaml`, logging in `zproject/computed_settings.py`, and `docs/production/troubleshooting.md`
- [X] T036 [US1] Mask feed secrets in error reports: add `url`, `username`, `password` and `auth_header_value` handling to `ZulipExceptionReporterFilter` in `zerver/filters.py`, and drop query strings and request bodies for feed endpoints in `before_send` and `before_send_transaction` in `zproject/sentry.py` (R9); test both
- [X] T037 [US1] Document the three endpoints and the feed object in `zerver/openapi/zulip.yaml`, with examples in `zerver/openapi/python_examples.py` and any needed `zerver/openapi/curl_param_value_generators.py` entries; run `zerver.tests.test_openapi`
- [X] T038 [P] [US1] Create `web/src/channel_feeds.ts` (types, API calls, cached list dropped when no panel is open) and handle the event in `web/src/server_event_types.ts` and `web/src/server_events_dispatch.js`; also drop and refetch on `subscription`, `stream`, `user_group` and own-role events; test in `web/tests/channel_feeds.test.cjs` and `web/tests/dispatch.test.cjs`
- [X] T039 [US1] Create the add form and preview in `web/src/channel_feeds_ui.ts`, `web/templates/channel_feeds/` and `web/styles/settings.css`: address, name, channel, topic, interval, authentication; private-address classification with a choice; a warning when credentials go over an unencrypted connection; raw excerpts inserted with `textContent`; loading, error and retry states
- [X] T040 [US1] Add **Organization settings → Channel feeds** in `web/src/settings_channel_feeds.ts`, `web/src/settings_sections.ts`, `web/src/settings_panel_menu.ts`, `web/templates/settings/channel_feeds_admin.hbs`, `web/templates/settings/admin_tab.hbs`, `web/templates/settings_overlay.hbs` and `web/src/hash_util.ts`, listing the feeds the user can list, with an **Add feed** button (FR-009)
- [X] T041 [US1] Add **Add feed** to the channel menu in `web/src/stream_popover.ts` and `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`, shown only when the feature is available and the user may add feeds, with that channel selected
- [X] T042 [US1] Verify US1 with `specs/001-channel-feeds/quickstart.md` scenarios 1 and 2, and check the form and page with the `visual-test` skill

**Checkpoint**: A feed can be added and posts by itself. This is the MVP

---

## Phase 4: User Story 2 - Maintain a feed that others added (Priority: P1)

**Goal**: Anyone who may maintain a channel's feeds can edit, move, pause, resume or delete them, and feeds outlive their creator, without exposing credentials or reposting items.

**Independent Test**: `quickstart.md` scenario 3: deactivate the creator, then pause, change the address and resume as another subscriber; nothing is reposted.

### Tests for User Story 2 ⚠️

- [X] T043 [P] [US2] Write maintenance tests in `zerver/tests/test_channel_feeds.py`: the edit row of the permission table for administrator, subscriber, creator, creator who lost access, non-posting subscriber and guest; a feed the caller cannot list gives the same error as a missing one; moving needs posting access at the destination; feeds run after the creator is deactivated, demoted or unsubscribed
- [X] T044 [P] [US2] Write address-change tests in `zerver/tests/test_channel_feeds_fetch.py`: every row of "Rules for changing an address" in `data-model.md` except the company-network column; recording servers confirm the new site never receives old credentials; `new_guids.xml` causes no reposts; undated items are remembered; change before the first success; edit during a fetch

### Implementation for User Story 2

- [X] T045 [US2] Add the maintenance rule (edit, pause, resume, delete, preview an edit) to `zerver/lib/channel_feeds/access.py`, and `can_maintain` to the serializer in `zerver/views/channel_feeds.py` (FR-021)
- [X] T046 [US2] Add `do_update_channel_feed` and `do_delete_channel_feed` to `zerver/actions/channel_feeds.py`: keep `data-model.md` `ChannelFeed.creator` and item history; check the destination and subscribe the Feed Bot on a move; discard credentials when the site, authentication type or header name changes without new ones; clear conditional state and set `data-model.md` `ChannelFeed.catch_up_before` on an address change; increment `data-model.md` `ChannelFeed.fetch_generation`; audit changed field names only; notify both channels' audiences on a move
- [X] T047 [US2] Add pause and resume to `zerver/actions/channel_feeds.py` following "State transitions" in `data-model.md`, using `data-model.md` `ChannelFeed.pause_reason`; refuse resume while secrets are missing; pause as needing secrets when decryption fails in `zerver/management/commands/process_channel_feeds.py`
- [X] T048 [US2] Apply rule 2 of "Rules for one successful check" in `data-model.md` in `record_feed_check` in `zerver/actions/channel_feeds.py`; a 304 does not clear the mark
- [X] T049 [US2] Add `PATCH` and `DELETE /channel_feeds/{feed_id}` and `feed_id` for preview to `zerver/views/channel_feeds.py` and `zproject/urls.py`, returning `credentials_discarded`; omitting `url` keeps the address; `is_private_url` is accepted only with `url`; a preview using a saved secret or saved private address returns no excerpt (FR-007); document in `zerver/openapi/zulip.yaml`
- [X] T050 [US2] Add the **Feeds** tab to channel settings in `web/src/stream_edit_toggler.ts`, `web/src/stream_edit.ts`, `web/src/hash_util.ts`, `web/src/hashchange.ts` and `web/templates/stream_settings/stream_settings.hbs`, listing name, host, topic, creator and paused state, for users who can list the channel's feeds; test in `web/tests/hash_util.test.cjs`
- [X] T051 [US2] Add edit, pause, resume and delete to `web/src/channel_feeds_ui.ts` and `web/templates/channel_feeds/`: the address field is blank and means "keep the current address"; warn before saving that credentials will be discarded; confirm deletion; hide controls when `can_maintain` is false; test in `web/tests/channel_feeds.test.cjs`
- [X] T052 [US2] Verify US2 with `specs/001-channel-feeds/quickstart.md` scenario 3, and check the tab and edit form with the `visual-test` skill

**Checkpoint**: Feeds can be run by a team without their creator

---

## Phase 5: User Story 3 - Follow a view in a feed reader (Priority: P1)

**Goal**: Any view has a signed link that works in a feed reader and shows only what its user may read at that moment.

**Independent Test**: `quickstart.md` scenario 6: compare each kind of link with its view, then remove and restore access.

**Depends on**: Foundational only.

### Tests for User Story 3 ⚠️

- [X] T053 [P] [US3] Write the access matrix in `zerver/tests/test_feed_links.py`: for each view type × role × channel type, the feed's message IDs equal `GET /messages` as that user, before and after an access change, including with `If-None-Match`; includes protected history, a guest who cannot see a sender, muted users and a soft-deactivated user (SC-004)
- [X] T054 [P] [US3] Write link tests in `zerver/tests/test_feed_links.py`: canonical paths only; round trip for every view in `contracts/feed-links.md`; one altered character, unknown user, bot, other organization, deactivated user and reset all give byte-identical 404s; every row of "Which changes break a link"; empty feed identical for lost, deleted and never existing views; no presence, activity or read-state change
- [X] T055 [P] [US3] Write document and reuse tests in `zerver/tests/test_feed_links.py`: valid Atom and JSON Feed 1.1, characters invalid in XML, absolute links, spoilers, uploads still protected; two users' mentions and two protected histories loading alternately; edits and deletions appear on the next request; documents contain neither `u` nor `sig`

### Implementation for User Story 3

- [X] T056 [US3] **Before any task that serves links**: keep signatures out of logs with `location /feed/` in `puppet/zulip/files/nginx/zulip-include-frontend/app`, a log format in `puppet/zulip/templates/nginx.conf.template.erb`, `log-format` in `puppet/zulip/templates/uwsgi.ini.template.erb`, and `/feed/` in the rules of `zproject/sentry.py`, as in R9; log only operator names in Django
- [X] T057 [US3] Implement the path grammar in `zerver/lib/feed_links.py`: narrow ↔ canonical path, including `empty-topic`, `/with/` anchoring to the latest accessible message, sorted IDs for direct messages, dropped `near`, and the 1,500-character limit (R10)
- [X] T058 [US3] Add signing to `zerver/lib/feed_links.py`: create `data-model.md` `FeedLinkSecret.secret` on first use without a race, sign as in `contracts/feed-links.md`, verify in constant time with a dummy secret for unknown users, and `do_reset_feed_links` with an audit entry in `zerver/actions/channel_feeds.py`
- [X] T059 [P] [US3] Implement Atom and JSON Feed 1.1 output in `zerver/lib/feed_documents.py` using `zerver/lib/message_html.py`, with the content rules and the generic empty feed in `contracts/feed-links.md`
- [X] T060 [US3] Create the signed path of `zerver/views/feed_links.py` in exactly the "Order of processing" of `contracts/feed-links.md`: reactivate a soft-deactivated user, fetch through the function from T004, add negated `sender` terms for muted users, and turn any narrow or access error into the empty feed; route `/feed/` in `zproject/urls.py` outside `rest_dispatch`, and exempt it from session, cookie and activity handling in `zerver/middleware.py` where needed
- [X] T061 [US3] Add the fingerprint, `ETag`, memcached reuse and response headers to `zerver/lib/feed_links.py` and `zerver/views/feed_links.py` (R12); no return, including 304, before access checks and message lookup
- [X] T062 [US3] Add `feed_link_by_user` and `feed_link_by_ip` to `zproject/default_settings.py` and `zerver/lib/rate_limiter.py`; count failed signatures against the IP limit; test in `zerver/tests/test_feed_links.py`
- [X] T063 [US3] Add `POST /feed_links` and `POST /feed_links/reset` to `zerver/views/feed_links.py` and `zproject/urls.py`, refusing bots and views the user cannot open; document in `zerver/openapi/zulip.yaml`
- [X] T064 [US3] Create `web/src/feed_links.ts`: request a link for a filter, copy it, offer Atom and JSON, and warn that anyone with the link can read the view; handle a failed request and a refused clipboard; test in `web/tests/feed_links.test.cjs`
- [X] T065 [US3] Add **Copy feed link** to the channel, topic and starred-messages menus in `web/src/stream_popover.ts`, `web/src/topic_popover.ts`, `web/src/left_sidebar_navigation_area_popovers.ts` and their templates in `web/templates/popovers/left_sidebar/`
- [X] T066 [US3] Add the "View options" button with **Copy feed link** to `web/src/message_view_header.ts`, `web/templates/message_view_header.hbs` and `web/styles/message_view_header.css`, for mentions, direct message, group direct message and search views as well as the others, including for guests (R17)
- [X] T067 [US3] Add **Reset my feed links** with a confirmation to **Account & privacy** in `web/src/settings_account.ts` and `web/templates/settings/account_settings.hbs` (decision 3 above)
- [X] T068 [US3] Verify US3 with `specs/001-channel-feeds/quickstart.md` scenario 6, and check the menus and header with the `visual-test` skill

**Checkpoint**: Feeds out works for every signed-in view

---

## Phase 6: User Story 4 - Read intranet feeds (Priority: P2)

**Goal**: Administrators of self-hosted organizations can add feeds inside networks the operator approved, and nothing else internal becomes reachable.

**Independent Test**: `quickstart.md` scenario 4.

**Depends on**: US1 and US2.

### Tests for User Story 4 ⚠️

- [X] T069 [P] [US4] Write destination tests in `zerver/tests/test_channel_feeds_fetch.py`: a table covering every rule in R5, including IPv4-mapped IPv6, this host's own address and a configured service inside an approved network, and public addresses; a name whose answer changes between lookups; redirects to each; no `.netrc` or proxy use; `custom_ca_path` honored (SC-006)
- [X] T070 [P] [US4] Write mark tests in `zerver/tests/test_channel_feeds.py`: non-administrators cannot set or preview with the mark; option refused with no approved networks and on Zulip Cloud; a non-administrator's move to another site removes the mark, an administrator's keeps it; a permanent redirect to another site removes it

### Implementation for User Story 4

- [X] T071 [US4] Implement `check_internal_destination` and `InternalFeedSession` in `zerver/lib/channel_feeds/internal_network.py` as in R5: refusals before approvals, connection to the exact address checked, hostname kept for `Host`, SNI and certificates, `trust_env = False`; use it from `fetch_feed` in `zerver/lib/channel_feeds/fetch.py` for marked feeds only
- [X] T072 [P] [US4] Add a Django system check in `zerver/checks.py` that rejects malformed entries in `CHANNEL_FEEDS_APPROVED_NETWORKS` and `CHANNEL_FEEDS_DENIED_NETWORKS`; test it in `zerver/tests/test_channel_feeds_fetch.py`
- [X] T073 [US4] Accept `on_company_network` in create, edit and preview in `zerver/views/channel_feeds.py` and `zerver/actions/channel_feeds.py`, setting `data-model.md` `ChannelFeed.on_company_network` under the rules in `zerver/lib/channel_feeds/access.py` and "Rules for changing an address"; return `company_network_removed`; write the separate audit entry; add `server_channel_feeds_company_network_available` to `zerver/lib/events.py`; document both in `zerver/openapi/zulip.yaml`
- [X] T074 [US4] Add **This feed is on our company network** to the form in `web/src/channel_feeds_ui.ts` and `web/templates/channel_feeds/`: offered to administrators, unavailable with an explanation of what the operator must configure on self-hosted servers; warn non-administrators before a change that removes the mark; show the building icon in both lists
- [X] T075 [P] [US4] Document approving networks, `CHANNEL_FEEDS_DENIED_NETWORKS` for multi-server deployments, private CAs and the proxy-only limitation in `docs/production/system-configuration.md`, and the direct connection in `docs/production/securing-your-zulip-server.md`
- [X] T076 [US4] Verify US4 with `specs/001-channel-feeds/quickstart.md` scenario 4, using a second machine or container

**Checkpoint**: Intranet feeds work without widening other access

---

## Phase 7: User Story 5 - See and understand feed problems (Priority: P2)

**Goal**: Members see each feed's health and are told once in the topic when a feed breaks.

**Independent Test**: `quickstart.md` scenario 5.

**Depends on**: US1 and US2.

- [X] T077 [P] [US5] Write failure tests in `zerver/tests/test_channel_feeds.py`: one notice at the third failure and none after; excerpt only for feeds with no credentials, private address or mark; pause and edited notice at the first failure 7 days or more after `failing_since`; reset on success; a deleted notice is replaced; an archived channel gives none; a health change sends one event and an unchanged check sends none
- [X] T078 [US5] Implement failure notices and automatic pausing in `zerver/actions/channel_feeds.py` and `zerver/lib/channel_feeds/format.py`, following "State transitions" in `data-model.md` and `contracts/messages-and-opml.md`, using `data-model.md` `ChannelFeed.consecutive_failures`, `data-model.md` `ChannelFeed.failing_since`, `data-model.md` `ChannelFeed.last_http_status` and `data-model.md` `ChannelFeed.failure_notice_message_id`
- [X] T079 [US5] Show status, last check and a plain description for each error code and pause reason in `web/src/channel_feeds_ui.ts`, `web/src/settings_channel_feeds.ts` and `web/templates/channel_feeds/`; test the descriptions in `web/tests/channel_feeds.test.cjs`; verify with `quickstart.md` scenario 5 and the `visual-test` skill

**Checkpoint**: A broken feed is visible and explained

---

## Phase 8: User Story 6 - Public feeds for web-public channels (Priority: P2)

**Goal**: Web-public channels and topics have links that carry no identity.

**Independent Test**: `quickstart.md` scenario 7.

**Depends on**: US3.

- [X] T080 [US6] Write tests in `zerver/tests/test_feed_links.py`: unsigned links work only for channel and topic paths of web-public channels; content equals what a logged-out visitor sees; making the channel non-public gives 404 on the next request, also with `If-None-Match`; that 404 is byte-identical to the one for a missing channel; organizations without web-public access refuse
- [X] T081 [US6] Implement unsigned links in `zerver/views/feed_links.py` as in R11 and step 4 of `contracts/feed-links.md`, using the spectator query with `channels:web-public`; return `public_atom_url` and `public_json_url` from `POST /feed_links`; document in `zerver/openapi/zulip.yaml`
- [X] T082 [US6] Offer the public link for web-public channels and topics in `web/src/feed_links.ts`, clearly distinguished from the personal link; test in `web/tests/feed_links.test.cjs`
- [X] T083 [US6] Verify US6 with `specs/001-channel-feeds/quickstart.md` scenario 7, and check the link choice with the `visual-test` skill

**Checkpoint**: All beta stories are complete

---

## Phase 9: Beta Readiness (Cross-Cutting)

**Purpose**: What must hold across US1–US6 before the feature is on by default

- [X] T084 [P] Write one end-to-end secrets test in `zerver/tests/test_channel_feeds.py` that takes a feed and a feed link with distinctive secrets through create, edit, failure, redirect, pause and delete, then searches responses, events, audit rows, messages, logs, error reports and an organization export for them (SC-005)
- [X] T085 [P] Add the three counts in R16 to `analytics/lib/counts.py`, record them in `zerver/actions/channel_feeds.py` and `zerver/views/feed_links.py` with fixed subgroups only, and test in `analytics/tests/test_counts.py`
- [X] T086 Create `zerver/management/commands/channel_feed_stats.py`, which prints the counts and the number of feeds per organization, and test it in `zerver/tests/test_channel_feeds.py` (FR-055) (depends on T085)
- [X] T087 [P] Write the help page `starlight_help/src/content/docs/channel-feeds.mdx` (adding, permission, maintaining, credentials, company networks, troubleshooting), following `docs/documentation/helpcenter.md`; add it to `starlight_help/astro.config.mjs`, and settings links to `starlight_help/src/components/SettingsSteps.astro`
- [X] T088 Write the help page `starlight_help/src/content/docs/follow-views-in-a-feed-reader.mdx`: copying, public links, who can read a link, resetting, and that downloaded messages cannot be recalled; add it to `starlight_help/astro.config.mjs`, and link it from `starlight_help/src/content/docs/link-to-a-message-or-conversation.mdx` (after T087, which edits the same sidebar)
- [X] T089 [P] Document the worker, reuse and access rules in a new `docs/subsystems/channel-feeds.md` listed in `docs/subsystems/index.md`; warn in `docs/production/reverse-proxies.md` that operators' own proxies log signatures; add `channel_feed_stats` to `docs/production/management-commands.md`
- [X] T090 Run a load test with 1,000 feeds, 10% of them timing out, and 500 readers of one channel; record in `specs/001-channel-feeds/quickstart.md` the delay of new items, the share of reused responses and the effect on sending messages, against SC-002 and SC-008
- [X] T091 On a production-style install, run every check in "Before release" in `specs/001-channel-feeds/quickstart.md`, including the **Verify** items in R4 and R9 and the feed readers in SC-007, and record the results there. Report any that could not be run. *Not run: loading links in Outlook, Feedly and another reader, and anything that needs a full production install; see "Results" in `quickstart.md`*
- [X] T092 Once T084–T091 are done, set `CHANNEL_FEEDS_ENABLED = True` in `zproject/default_settings.py`

**Checkpoint**: Ready for beta

---

## Phase 10: User Story 7 - Move feeds between organizations (Priority: P3)

**Goal**: Administrators export feeds as OPML without secrets and import the file elsewhere.

**Independent Test**: `quickstart.md` scenario 8.

**Depends on**: US1, US2 and US4. Ships at GA.

- [X] T093 [P] [US7] Write tests in `zerver/tests/test_channel_feeds_opml.py`: no secret in the file; `zulip:needs`; feeds in private channels the exporter cannot read are omitted and counted; round trip; nested file from another reader; unusable and unmatched channel names reported identically; mark and credentials ignored and reported; one bad entry does not stop others; size, entry and feed-cap limits; external entities inert; administrators only
- [X] T094 [US7] Implement export and import in `zerver/lib/channel_feeds/opml.py` as in R15 and `contracts/messages-and-opml.md`: export uses content access, not administrator metadata access; import creates each entry through the same checks and `do_create_channel_feed` as the add form, paused with `data-model.md` `ChannelFeed.pause_reason` when secrets are needed, and spreads `data-model.md` `ChannelFeed.next_check_at` randomly within the interval
- [X] T095 [US7] Add `GET /channel_feeds/export` and `POST /channel_feeds/import` to `zerver/views/channel_feeds.py` and `zproject/urls.py`, with audit entries; document in `zerver/openapi/zulip.yaml`
- [X] T096 [US7] Add export and import to `web/src/settings_channel_feeds.ts` and `web/templates/settings/channel_feeds_admin.hbs`: file and fallback channel, result per entry, and the list of feeds needing secrets with a link to edit each; test in `web/tests/settings_channel_feeds.test.cjs`; check with the `visual-test` skill
- [X] T097 [P] [US7] Write moving feeds into `starlight_help/src/content/docs/channel-feeds.mdx`, and state in `starlight_help/src/content/docs/export-your-organization.mdx` and `docs/production/export-and-import.md` that organization exports leave feeds out
- [X] T098 [US7] Verify US7 with `specs/001-channel-feeds/quickstart.md` scenario 8

**Checkpoint**: All stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Replacing `zulip_rss` (FR-056) and final checks for GA

- [X] T099 Give the RSS integration its own page `templates/zerver/integrations/rss.md` through `doc` in `zerver/lib/integrations.py`, linking to `#organization/channel-feeds/migrate` (R18)
- [X] T100 Handle that link in `web/src/hashchange.ts` and `web/src/settings_channel_feeds.ts`: open the add form and, after saving, offer to deactivate a bot the user may already administer, using the existing endpoint and a confirmation; test in `web/tests/settings_channel_feeds.test.cjs`
- [X] T101 Extend the secrets test from T084 in `zerver/tests/test_channel_feeds.py` to OPML export and import
- [X] T102 Run everything in "Automated checks" in `specs/001-channel-feeds/quickstart.md`, and check backend coverage of the new files
- [X] T103 Run the `self-review` skill's checklist on each branch, and collect the topics in "Review before merging" in `specs/001-channel-feeds/plan.md` and the decisions above for the named reviewers

---

## Dependencies & Execution Order

### Story order

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1) ─▶ US2 (P1) ─┬─▶ US4 (P2) ─▶ US7 (P3, GA)
                       │                         └─▶ US5 (P2)
                       └─▶ US3 (P1) ─▶ US6 (P2)

US1–US6 ─▶ Beta readiness ─▶ US7 ships ─▶ Polish
```

- **US1**: needs Foundational only.
- **US2**: needs feeds to exist (US1).
- **US3**: needs Foundational only, so it can be built alongside US1 and US2.
- **US4**: needs the fetcher and form (US1) and the address-change rules (US2).
- **US5**: needs the worker (US1) and the Feeds tab (US2). It does not need US4.
- **US6**: needs the feed view (US3).
- **US7**: needs create, pause and the mark (US1, US2, US4).

### Order that must not change

- T004 before T060: feed links must use the message view's own query.
- T012 before T028: the Feed Bot must be protected before it is subscribed to a private channel.
- T036 before the feature is used with real credentials, and T056 before T060 is deployed.
- T084–T091 before T092.

### Within a story

Tests, then library code, then actions, then views and API documentation, then web, then the quickstart check.

### Shared files

These are edited by several stories, so parallel branches need care: `zerver/openapi/zulip.yaml`, `zproject/urls.py`, `zproject/default_settings.py`, `zproject/sentry.py`, `zerver/actions/channel_feeds.py`, `web/src/stream_popover.ts`. Test tasks marked [P] in the same file add separate test classes, and can be written in parallel but must be merged one at a time.

---

## Parallel Examples

```text
Foundational   T005 moved HTML helpers | T010 Feed Bot | T015 audit log types
US1            T018–T022 tests; then T023 fetch.py | T024 parse.py | T025 format.py; T038 web data module alongside the API
US2            T043 maintenance tests | T044 address-change tests
US3            T053 | T054 | T055 tests; then T059 documents alongside T057–T058 links
US4            T069 | T070 tests; then T071 connection | T072 system check | T075 documentation
US5            T077 tests alongside US4 or US6 work
US6            T080 tests alongside US4 or US5 work
US7            T093 tests | T097 documentation
Beta           T084 | T085 | T087 | T089
```

With two developers after Foundational: one takes US1 → US2 → US5 → US4, the other US3 → US6 → metrics and help pages.

---

## Implementation Strategy

### MVP first (User Story 1)

1. Complete Setup and Foundational (T001–T017).
2. Complete US1 (T018–T042).
3. **Stop and validate** with quickstart scenarios 1 and 2. The feature stays off by default, so merging this exposes nothing.

US1 alone is a demonstration, not a release: until US2 there is no way to pause, edit or delete a feed.

### Incremental delivery

1. US2, so that feeds can be maintained.
2. US3, the core of feeds out.
3. US4, US5 and US6, in any order.
4. Beta readiness, then turn the feature on (T092).
5. US7 and Polish for GA.

Get the security review of T012, T056–T061 and T071 before merging them, as `AGENTS.md` asks.
