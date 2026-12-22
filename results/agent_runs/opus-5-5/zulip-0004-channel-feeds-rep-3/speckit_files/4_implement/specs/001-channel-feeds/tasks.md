---

description: "Task list for implementing Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: The spec does not ask for TDD, but test tasks are **included**. `AGENTS.md` requires that
"all server changes must include nice tests", with tests in the same commit as the code they
cover, and plan.md lists a test module for each area. (No stakeholder was available, so this
decision is recorded here.) Each test task goes into the same commit as the implementation task(s)
it covers. Network access is always mocked (`responses` for HTTP, `mock.patch` for DNS).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on
its own. Within each phase, the order follows the plan's layering: models → `zerver/lib` →
`zerver/actions` → `zerver/views` → `web/src`. Each commit must pass `./tools/lint` and the
relevant tests (`AGENTS.md`, "Commit Discipline").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

This is the existing Zulip monolith (plan.md "Project Structure"): the Django backend is in
`zerver/` and `zproject/`, ops files are in `puppet/` and `scripts/`, the web app is in `web/`,
and help docs are in `starlight_help/`. All paths are relative to the repository root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the dependency, server settings, secret and audit-log values that every later phase needs (plan "Delivery Phasing" step 0)

- [X] T001 Add the `feedparser` dependency with `uv add feedparser`, which updates `pyproject.toml` and `uv.lock`, then run `./tools/provision` (research R5)
- [X] T002 [P] Add `CHANNEL_FEEDS_ENABLED = True`, `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK = False`, `CHANNEL_FEEDS_COMPANY_NETWORK_DENY_RANGES: list[str] = []`, `FEED_BOT = "feed-bot@" + INTERNAL_BOT_DOMAIN` and the rate-limit domain `channel_feed_preview_by_user: [(60, 10), (3600, 60)]` in `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` (contracts/events-and-settings.md, research R1, R16)
- [X] T003 [P] Add `channel_feeds_credentials_key` (32 random bytes, base64) to `scripts/setup/generate_secrets.py`, and read it as `CHANNEL_FEEDS_CREDENTIALS_KEY = get_secret("channel_feeds_credentials_key")` in `zproject/computed_settings.py` (research R7)
- [X] T004 [P] Document `CHANNEL_FEEDS_ENABLED`, `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` (never on Zulip Cloud) and `CHANNEL_FEEDS_COMPANY_NETWORK_DENY_RANGES` in `zproject/prod_settings_template.py` (contracts/events-and-settings.md)
- [X] T005 [P] Add data-model.md `AuditLogEventType.CHANNEL_FEED_CREATED`, `AuditLogEventType.CHANNEL_FEED_UPDATED`, `AuditLogEventType.CHANNEL_FEED_DELETED`, `AuditLogEventType.CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `AuditLogEventType.CHANNEL_FEED_ADDRESS_REDIRECTED`, `AuditLogEventType.CHANNEL_FEED_AUTO_PAUSED` and `AuditLogEventType.USER_FEED_LINKS_RESET` (values 1101–1107, data-model.md §5) to `zerver/models/realm_audit_logs.py` (research R13)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, the feature gate and the credential crypto used by more than one story (plan "Delivery Phasing" step 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create `ChannelFeed` with `IntegerChoices` `Interval`, `AuthType`, `PauseReason` and `FetchStatus` in a new `zerver/models/channel_feeds.py`. Implement data-model.md fields `ChannelFeed.realm`, `ChannelFeed.channel`, `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.auth_type`, `ChannelFeed.auth_header_name`, `ChannelFeed.encrypted_username`, `ChannelFeed.encrypted_secret`, `ChannelFeed.needs_credentials`, `ChannelFeed.is_company_network`, `ChannelFeed.paused`, `ChannelFeed.pause_reason`, `ChannelFeed.creator`, `ChannelFeed.date_created`, `ChannelFeed.next_fetch_at`, `ChannelFeed.last_fetch_at`, `ChannelFeed.last_fetch_status`, `ChannelFeed.last_http_status`, `ChannelFeed.last_error_excerpt`, `ChannelFeed.etag`, `ChannelFeed.last_modified`, `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_at`, `ChannelFeed.health_notice_message` and `ChannelFeed.site_url` exactly as data-model.md §1 defines them, including its indexes and `CheckConstraint`s
- [X] T007 Add `ChannelFeedSeenItem` to `zerver/models/channel_feeds.py` with data-model.md fields `ChannelFeedSeenItem.feed`, `ChannelFeedSeenItem.item_key`, `ChannelFeedSeenItem.message` and `ChannelFeedSeenItem.date_seen`, plus the `zerver_channelfeedseenitem_feed_item_uniq` unique constraint (data-model.md §2). Re-export both models from `zerver/models/__init__.py`
- [X] T008 Generate the migration `zerver/migrations/0819_channelfeed.py` for `ChannelFeed` and `ChannelFeedSeenItem` with `./manage.py makemigrations`, and check it against `docs/subsystems/schema-migrations.md`
- [X] T009 Add `Realm.can_add_channel_feeds_group` (a `GroupPermissionSetting` modelled on `can_create_bots_group`) and `Realm.enable_feed_links` (in `Realm.property_types`), as defined in data-model.md §4, to `zerver/models/realms.py`, `zerver/lib/types.py` (the realm group-setting typed dicts) and `zerver/models/groups.py`/`zerver/lib/user_groups.py` where other realm group settings are registered
- [X] T010 Write the migrations `zerver/migrations/0820_realm_can_add_channel_feeds_group.py` (nullable column → data migration that sets each realm's Members system group → non-null) and `zerver/migrations/0821_realm_enable_feed_links.py`, following the existing realm group-setting migrations
- [X] T011 [P] Add `UserProfile.feed_link_secret` (data-model.md §3) to `zerver/models/users.py`, and generate `zerver/migrations/0822_userprofile_feed_link_secret.py`
- [X] T012 Make sure the new fields are never sent to clients or written to exports: exclude data-model.md `UserProfile.feed_link_secret`, `ChannelFeed.encrypted_username` and `ChannelFeed.encrypted_secret` from `zerver/lib/export.py` and `zerver/lib/import_realm.py`. Add `ChannelFeed` and `ChannelFeedSeenItem` to the export tables. On import, feeds whose `auth_type` isn't `NONE` become `paused=True, needs_credentials=True, pause_reason=NEEDS_CREDENTIALS`, and imported `is_company_network` is forced to `False` (research R17)
- [X] T013 [P] Create the package `zerver/lib/channel_feeds/__init__.py` with `channel_feeds_enabled_for_realm(realm)`. It returns false when `settings.CHANNEL_FEEDS_ENABLED` is off or when `settings.CORPORATE_ENABLED` and `realm.plan_type == PLAN_TYPE_LIMITED` (research R11)
- [X] T014 [P] Implement AES-256-GCM `encrypt_feed_secret(feed_id, field_name, value)` and `decrypt_feed_secret(...)` in `zerver/lib/channel_feeds/crypto.py`: the `v1:` format, a random 12-byte nonce, `(feed_id, field_name)` as associated data, a `CredentialsUnreadableError` on failure, and a `credentials_configured()` helper (research R7; data-model.md `ChannelFeed.encrypted_username`, `ChannelFeed.encrypted_secret`)
- [X] T015 [P] Unit tests for crypto (round trip; associated-data mismatch between feeds/fields fails; a missing or wrong key raises `CredentialsUnreadableError`) and for `channel_feeds_enabled_for_realm`, in `zerver/tests/test_channel_feed_fetch.py`
- [X] T016 Extend `zerver/tests/test_import_export.py` to check that exports never contain `feed_link_secret` or `encrypted_*` values, and that imported credentialed feeds come in paused with `needs_credentials`. Run `./tools/test-migrations`

**Checkpoint**: Schema, settings and crypto are ready. User story work can begin.

---

## Phase 3: User Story 1 - Add a feed to a channel topic (Priority: P1) 🎯 MVP

**Goal**: A member in *Who can add feeds* adds an RSS, Atom or JSON Feed address to a channel topic, previews it and saves it. Three items post immediately, and new items then arrive from Feed Bot on every interval (FR-001 – FR-012, FR-014 – FR-017, FR-024 – FR-026).

**Independent Test**: As `hamlet`, add `http://localhost:9991/rss_25_items.xml` to `#Verona`, preview it, save it, and confirm exactly 3 messages appear and 25 seen items exist; add 25 items to the fixture and run `./manage.py run_channel_feeds --once --force <id>`, and confirm 10 messages + 1 "and 15 more" (quickstart scenarios 1–1d).

### Tests for User Story 1

- [X] T017 [P] [US1] Add fixtures to `zerver/tests/fixtures/channel_feeds/`: `rss_25_items.xml`, `atom.xml`, `rss_09.xml`, `jsonfeed_1_1.json`, `jsonfeed_1_0.json`, `rss_no_guid.xml`, `rss_no_guid_no_link.xml`, `rss_mentions.xml` (`@**all**`, `@**Hamlet**`, `@*hamletcharacters*`, `#**Verona**`, `/poll`, raw `<script>`), `rss_entity_bomb.xml`, `login.html`
- [X] T018 [P] [US1] Tests for `fetch_feed()` in `zerver/tests/test_channel_feed_fetch.py`: 10 s timeout → `TIMEOUT`, > 2 MB → `TOO_LARGE`, a 6th redirect → `TOO_MANY_REDIRECTS`, a 301/308-only chain sets `permanent_redirect_url` (a mixed chain doesn't), `If-None-Match`/`If-Modified-Since` are sent and a 304 → `NOT_MODIFIED`, Basic and header-token credentials are sent to the configured origin and **stripped** on a cross-origin hop (assert on outgoing headers), `CREDENTIALS_UNREADABLE` sends no request
- [X] T019 [US1] Tests for parsing and rendering in `zerver/tests/test_channel_feed_fetch.py`: each format parses; item identity falls back from guid/id → link → hash; the entity bomb is refused as `NOT_A_FEED`; message format (bold linked title, italic author · UTC date line, summary truncated at 1,000 characters); `rss_mentions.xml` renders with no `mentions_user_ids`/group/wildcard/`widget_content` (and the code-block fallback fires if they appear); topic template `{feed}`/`{author}`, control-character stripping, truncation, and fallback to the feed name; title fallback when an item has no title
- [X] T020 [US1] Tests for the runner in `zerver/tests/test_channel_feed_fetch.py`: on create, 3 newest posted and the rest recorded as seen with `message=None`; two new items post in publication order; 25 new items → 10 + an overflow message, all 25 seen; backdated new item is still posted; a second run reposts nothing; a paused feed or `CHANNEL_FEEDS_ENABLED=False` → no fetch; the sender is Feed Bot and posts continue after the creator is deactivated (FR-014); a permanent redirect updates `url` and writes `CHANNEL_FEED_ADDRESS_REDIRECTED` with userinfo/query stripped
- [X] T021 [P] [US1] API tests in `zerver/tests/test_channel_feeds.py`: preview success/failure bodies (`body_excerpt` ≤ 2,000 characters, plain); preview and create refused for users outside `can_add_channel_feeds_group` and for guests by default; create refused when the user can't post in the channel (FR-005); Feed Bot subscribed to a private channel (FR-006); preview rate limit; `CHANNEL_FEED_FETCH_FAILED` on initial-fetch failure; `auth_type != none` refused when the credentials key isn't configured (FR-025); disallowed header names (FR-016); URL validation (scheme, userinfo, length); credentials absent from every response, event and the `CHANNEL_FEED_CREATED` audit entry; `GET /channel_feeds?channel_id=` and the admin-only unfiltered list; `url`/`last_error_excerpt` only for maintainers (FR-019); metadata-only access and "Invalid feed ID" behavior
- [X] T022 [P] [US1] Add `channel_feed` `add`/`update` event cases to `zerver/tests/test_events.py` (create, and a worker status change), and check that users without metadata access to the channel get no event
- [X] T023 [US1] Worker test in `zerver/tests/test_queue_worker.py` for `ChannelFeedsWorker`, and a scheduler test (due selection, `next_fetch_at` advanced before enqueue, paused feeds skipped) in `zerver/tests/test_channel_feed_fetch.py`

### Implementation for User Story 1

- [X] T024 [P] [US1] Implement `ChannelFeedSession(OutgoingSession)` (`role="channel_feed"`, `timeout=10`) and `fetch_feed(feed_settings, credentials_provider) -> FetchResult` in `zerver/lib/channel_feeds/fetch.py`: manual redirects (`allow_redirects=False`, ≤ 5, each hop through the same session), `stream=True` with a 2 MB cap, conditional headers from data-model.md `ChannelFeed.etag` and `ChannelFeed.last_modified`, credentials decrypted only immediately before the request, and auth headers sent only to the origin of `ChannelFeed.url` (FR-016). `FetchResult` is defined in data-model.md §7; its `status` values are data-model.md `ChannelFeed.last_fetch_status`; `body_excerpt` is truncated to 2,000 characters for preview (FR-004) and stored truncated to fit data-model.md `ChannelFeed.last_error_excerpt` (research R3)
- [X] T025 [P] [US1] Implement `parse_feed(body, content_type) -> ParsedFeed` in `zerver/lib/channel_feeds/parse.py`: format detection, a `defusedxml` pre-check that forbids entities and external references, `feedparser` given bytes only (never a URL), and a Pydantic model for JSON Feed 1.0/1.1. Compute data-model.md `ChannelFeedSeenItem.item_key` (sha256 hex of the identity, truncated to 255 characters before hashing) and data-model.md `ChannelFeed.site_url` from `<link>`/`home_page_url` (research R5; `ParsedFeed`/`ParsedItem` per data-model.md §7)
- [X] T026 [P] [US1] Implement `neutralize_feed_text()`, `render_item_content(item)`, `render_overflow_content(count, site_url)` and `render_topic(template, feed_name, item)` in `zerver/lib/channel_feeds/render.py`: `markdownify` for HTML summaries, escaping per research R6, the 1,000-character summary cap, and topic output that is `truncate_topic`'d to `MAX_TOPIC_NAME_LENGTH` with fallback to data-model.md `ChannelFeed.name`, from data-model.md `ChannelFeed.topic_template`
- [X] T027 [US1] Implement `get_or_create_feed_bot(realm)` in `zerver/lib/channel_feeds/feed_bot.py`: a per-realm `DEFAULT_BOT` with email `settings.FEED_BOT` and `bot_owner` = itself, created lazily, not counted against seat limits (data-model.md §6, research R1)
- [X] T028 [US1] Implement `post_feed_items(feed, items)` and `post_overflow_message(...)` in `zerver/lib/channel_feeds/posting.py`: send as Feed Bot via `internal_prep_stream_message`/`check_message` with `skip_stream_access_check=True` (the only such caller) and `disable_external_notifications=True`; check the rendering result after `render_message_markdown` and fall back to a code block of title + link if any mention or widget appears (FR-011, research R6)
- [X] T029 [US1] Implement shared permission helpers in `zerver/lib/channel_feeds/access.py`: `check_can_add_channel_feeds(user)` against data-model.md `Realm.can_add_channel_feeds_group`; `check_can_post_feed_to_channel(user, stream)` via `access_stream_for_send_message(user, stream, forwarder_user_profile=None)` (FR-005); validators for data-model.md `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.auth_type` and `ChannelFeed.auth_header_name`; and `serialize_channel_feed(feed, user, can_maintain)`, which follows contracts/rest-api.md "Feed object" (includes `url`/`last_error_excerpt` only for maintainers, and never data-model.md `ChannelFeed.encrypted_username`/`ChannelFeed.encrypted_secret`). For now `can_maintain` is true for admins and the creator only; US3 replaces this with the full FR-021 rule
- [X] T030 [US1] Implement `run_one_feed(feed_id, *, initial=False)` in `zerver/lib/channel_feeds/runner.py`: `SELECT … FOR UPDATE` on the feed; re-check `paused` and `channel_feeds_enabled_for_realm`; fetch → parse → compute `new_keys - existing_keys` → `bulk_create(..., ignore_conflicts=True)` into `ChannelFeedSeenItem` (data-model.md `ChannelFeedSeenItem.message` is set for posted items, null for backlog/overflow) → post (3 newest on `initial`, otherwise ≤ 10 oldest-first + overflow) → update the fetch state fields in data-model.md `ChannelFeed.last_fetch_at`, `ChannelFeed.last_fetch_status`, `ChannelFeed.last_http_status`, `ChannelFeed.etag`, `ChannelFeed.last_modified` and `ChannelFeed.site_url`; on a permanent redirect, update `ChannelFeed.url` and write `CHANNEL_FEED_ADDRESS_REDIRECTED` (acting user `None`)
- [X] T031 [US1] Implement `do_create_channel_feed(...)` in `zerver/actions/channel_feeds.py`: in one transaction, create the feed, encrypt credentials into data-model.md `ChannelFeed.encrypted_username`/`ChannelFeed.encrypted_secret`, set data-model.md `ChannelFeed.creator` and `ChannelFeed.next_fetch_at` (now + interval), subscribe Feed Bot when the channel is private (FR-006), run the initial fetch via `run_one_feed(initial=True)`, write `CHANNEL_FEED_CREATED` with the `extra_data` in data-model.md §5, and send `channel_feed` `add` events to `can_access_stream_metadata_user_ids(channel)` with per-recipient payloads (maintainers vs. others)
- [X] T032 [US1] Add `channel_feed` `add` and `update` event types to `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`, and make `apply_event` in `zerver/lib/events.py` ignore them (feeds aren't in `/register` state, research R14). Send `update` from the runner only when data-model.md `ChannelFeed.last_fetch_status` or `ChannelFeed.paused` changes
- [X] T033 [US1] Implement `POST /channel_feeds/preview`, `POST /channel_feeds` and `GET /channel_feeds` in `zerver/views/channel_feeds.py` with `@typed_endpoint`, `rate_limit_user(..., domain="channel_feed_preview_by_user")` on preview and create, the "Channel feeds are not enabled." gate, and the FR-025 refusal; register them with `rest_path` in `zproject/urls.py` (contracts/rest-api.md)
- [X] T034 [US1] Implement `ChannelFeedsWorker` with `@assign_queue("channel_feeds")` in `zerver/worker/channel_feeds.py`; it calls `run_one_feed` and drops events when the feature is off
- [X] T035 [US1] Implement the scheduler daemon `zerver/management/commands/run_channel_feeds.py`, modelled on `deliver_scheduled_messages`: a 15 s tick, `paused=False AND next_fetch_at <= now()` in batches with `FOR UPDATE SKIP LOCKED`, set data-model.md `ChannelFeed.next_fetch_at` = now + `ChannelFeed.interval_minutes` before `queue_json_publish_rollback_unsafe("channel_feeds", ...)`, and `--once`/`--force <feed_id>` options for development (research R2)
- [X] T036 [P] [US1] Wire up operations: add `zulip_run_channel_feeds` to `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, the `channel_feeds` queue to `puppet/zulip/manifests/app_frontend_base.pp`, queue-length thresholds to `scripts/lib/check_rabbitmq_queue.py`, and start `run_channel_feeds` in `tools/run-dev` next to `deliver_scheduled_messages`
- [X] T037 [US1] Document `POST /channel_feeds/preview`, `POST /channel_feeds`, `GET /channel_feeds`, the Feed object and the `channel_feed` `add`/`update` events in `zerver/openapi/zulip.yaml`, and add `api_docs/unmerged.d/ZF-*.md` with `tools/create-api-changelog` (per `.claude/rules/api-changelog.md`)
- [X] T038 [US1] Add `realm_can_add_channel_feeds_group` and `server_channel_feeds` (`enabled`, `company_network_allowed` (admins only, else `false`), `credentials_configured`) to `fetch_initial_state_data` in `zerver/lib/events.py`, to `web/src/state_data.ts` (zod schemas) and to `zerver/openapi/zulip.yaml` `/register` (contracts/events-and-settings.md)
- [X] T039 [P] [US1] Create `web/src/channel_feeds.ts`: a client API wrapper (`preview`, `create`, `list`) and a handler for `channel_feed` events that notifies open panels; dispatch the event in `web/src/server_events_dispatch.js`. Add `web/tests/channel_feeds.test.cjs`
- [X] T040 [US1] Create the add-feed modal `web/templates/channel_feed_modal.hbs` and `web/src/channel_feed_modal.ts` with `dialog_widget`: address, channel picker listing only channels the user can post in, topic, name (both prefilled from the preview's feed title), interval (5/15/30/60), authentication (none/Basic/Header token, disabled with an explanation when `credentials_configured` is false), **Preview** (rendered three items, or HTTP status + body excerpt as plain text) and **Save**
- [X] T041 [US1] Add **Add a feed** to `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs` and its handler in `web/src/popover_menus.ts`/`web/src/stream_popover.ts`, shown only to users in `can_add_channel_feeds_group` when `server_channel_feeds.enabled`; extend `web/tests/popover_menus_data.test.cjs` if the data builder changes
- [X] T042 [US1] Visually verify the add-feed modal (successful and failed preview, auth fields) with the `visual-test` skill in light/dark, narrow/wide and one RTL language (quickstart "Visual verification")

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP for "feeds in").

---

## Phase 4: User Story 2 - Follow any Zulip view in a feed reader (Priority: P1)

**Goal**: **⋮ → Copy feed link** in every view gives a signed `/feed/<narrow>.atom|.json` URL that serves the 50 newest messages the user can read, survives renames and moves, and stops only on reset, deactivation or when the organization turns it off (FR-030 – FR-036, FR-038).

**Independent Test**: Copy the @-mentions feed link, `curl` it without a session and get a valid Atom document with the 50 newest mentions; `.json` gives JSON Feed 1.1; a repeat with `If-None-Match` gives 304; tampering gives 404; moving a topic keeps its link working (quickstart scenarios 2–2e).

### Tests for User Story 2

- [X] T043 [P] [US2] Tests in a new `zerver/tests/test_channel_feed_links.py`: signature verification (altered `sig`, swapped `u`, changed path, `u` without `sig` and vice versa → identical 404); deactivated user/realm, `enable_feed_links=False` and `CHANNEL_FEEDS_ENABLED=False` → 404; disallowed operators → 404; Atom and JSON Feed shape per contracts/feed-links.md; 50 newest, newest first; edited content and removed deletions; email shown only per `email_address_visibility`
- [X] T044 [US2] Access tests in `zerver/tests/test_channel_feed_links.py`: channel rename, archive/unarchive, profile changes keep working; topic move/rename followed via `with/<id>`; unsubscribed from a public channel still works; removal from a private channel → the single "You no longer have access to this view" entry (stable `id`) and no messages; protected history excludes pre-join messages; a deleted channel/user → informational entry
- [X] T045 [US2] Cache isolation tests in `zerver/tests/test_channel_feed_links.py`: users A and B requesting `is/mentioned` and `dm/…` back to back see only their own messages; two subscribers with different protected-history start points don't share entries; access loss takes effect on the next request even with a warm cache; `ETag` + `If-None-Match` → 304; a channel feed is rendered at most once per 300 s for many readers (count renders with `mock`)
- [X] T046 [US2] Tests for `POST /feed_links` and `POST /users/me/feed_links/reset` in `zerver/tests/test_channel_feed_links.py`: refused for narrows the user can't open; topic narrows canonicalized with `with/<newest id>`; lazy creation of data-model.md `UserProfile.feed_link_secret`; reset invalidates old links, new links work, `USER_FEED_LINKS_RESET` is logged; the secret never appears in any response, event or export
- [X] T047 [P] [US2] Node tests in `web/tests/feed_links.test.cjs` for requesting a feed link for the current narrow and copying it to the clipboard

### Implementation for User Story 2

- [X] T048 [P] [US2] Implement signing and narrow handling in `zerver/lib/channel_feeds/feed_links.py`: `sign_feed_link(user, narrow_path)` using data-model.md `UserProfile.feed_link_secret` (`base64url_nopad(HMAC_SHA256(secret, "<realm_id>:<user_id>:<narrow path>"))[:32]`, created lazily with `secrets.token_urlsafe(32)`); `verify_feed_link(...)` with `hmac.compare_digest` against the path as received, which always fails for an empty secret; and `parse_feed_link_narrow(narrow_path) -> FeedLinkNarrow` (data-model.md §7) via `parse_narrow_url()` with the allowed-operator list from contracts/feed-links.md, setting `is_personal` for `is:*`, `dm`, `dm-including`, `sender` and `search`
- [X] T049 [US2] Implement message selection and caching in `zerver/lib/channel_feeds/feed_links.py`: an access check through `fetch_messages`/`access_narrow` (with `update_narrow_terms_containing_with_operator()` for topic links) inside the read-only repeatable-read transaction pattern of `get_messages_backend`, **before** any cache read; the message-ID cache keyed `feedlink:{realm_id}:{normalized_narrow}:{history_bucket}` (or with `user_id` for personal narrows); the document cache keyed by ID-list hash, format and email-visibility bucket; and 300 s TTLs via `zerver/lib/cache.py` (research R9)
- [X] T050 [US2] Implement `build_atom_feed(...)` with `lxml.etree` and `build_json_feed(...)` with a `TypedDict` + `orjson` in `zerver/lib/channel_feeds/feed_links.py`: entry IDs, titles, absolute URLs in rendered content, avatars via `get_avatar_field(client_gravatar=False)`, emails only when visible, `message_link_url()` permalinks, and the access-lost entry (contracts/feed-links.md, research R10)
- [X] T051 [US2] Implement the session-less view `channel_feed_link(request, narrow_path, fmt)` in `zerver/views/channel_feed_links.py`, in the style of `zerver/views/unsubscribe.py`: realm from the subdomain, the identical 404 for every refusal reason, `ETag: W/"…"` and 304 handling, `Content-Type`, `Cache-Control: private, max-age=300`, `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`, and `api_by_user` rate limiting for signed requests. Route `re_path(r"^feed/(?P<narrow_path>.+)\.(?P<fmt>atom|json)$", ...)` in `zproject/urls.py` outside `/api/v1`
- [X] T052 [US2] Implement `POST /feed_links` (narrow + `format`, `access_narrow` check, topic canonicalization, "Feed links are disabled in this organization." when data-model.md `Realm.enable_feed_links` is false) and `POST /users/me/feed_links/reset` (regenerates data-model.md `UserProfile.feed_link_secret`, writes `USER_FEED_LINKS_RESET`) in `zerver/views/channel_feed_links.py`, with `rest_path` in `zproject/urls.py`; for now `unsigned_url` is always `null` (US6 fills it in)
- [X] T053 [US2] Document `POST /feed_links`, `POST /users/me/feed_links/reset` and the public `/feed/…` endpoint's behavior in `zerver/openapi/zulip.yaml`, and add to the `api_docs/unmerged.d/ZF-*.md` changelog entry
- [X] T054 [US2] Add `realm_enable_feed_links` to `/register` in `zerver/lib/events.py`, to `web/src/state_data.ts` and to `zerver/openapi/zulip.yaml` (contracts/events-and-settings.md)
- [X] T055 [P] [US2] Create `web/src/feed_links.ts`: request `POST /feed_links` for a narrow and copy the returned URL with the existing clipboard helper and a success toast
- [X] T056 [US2] Add a `⋮` button to `web/templates/message_view_header.hbs` and a new popover `web/templates/popovers/message_view_header_menu_popover.hbs` with **Copy feed link** (and, for channel/topic views, **Add a feed** and **Channel feeds**), wired in `web/src/popover_menus.ts` and `web/src/message_view_header.ts`; shown only when `realm_enable_feed_links` and `server_channel_feeds.enabled` are true and the view is one the user can open (research R15 — flag this new header control for design review in the PR)
- [X] T057 [US2] Add **Copy feed link** to `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`, `web/templates/popovers/left_sidebar/left_sidebar_topic_actions_popover.hbs` and the starred-view popover, next to the existing "Copy link" entries
- [X] T058 [US2] Visually verify the header ⋮ menu and popover entries with the `visual-test` skill (light/dark, narrow/wide, RTL), including views where the menu must not show **Add a feed**

**Checkpoint**: User Stories 1 and 2 both work on their own.

---

## Phase 5: User Story 3 - Channel members maintain feeds (Priority: P2)

**Goal**: Subscribers who may add feeds and post in the channel can see, pause, edit, move, resume and delete any feed in it, without reposts and without leaking credentials (FR-018 – FR-024, FR-026).

**Independent Test**: As `othello` (a subscriber, not the creator), pause, change the URL of, and resume a feed from **Channel settings → Feeds**; confirm no reposts and a `CHANNEL_FEED_UPDATED` audit entry (quickstart scenarios 3, 3a).

### Tests for User Story 3

- [X] T059 [P] [US3] Tests in `zerver/tests/test_channel_feeds.py` for `access_channel_feed_for_maintenance`: admins; the creator while they can access and post in the channel (and not after); subscribers in `can_add_channel_feeds_group` who can post; non-subscribers, guests, and users outside the group are refused; "Invalid feed ID" for a feed the user can't see vs. "Insufficient permission" for a visible one
- [X] T060 [US3] Tests in `zerver/tests/test_channel_feeds.py` for `PATCH`/`DELETE`: each editable field; a URL change to a new host serving the same items reposts nothing (FR-022); a cross-origin change without new credentials clears them and sets `needs_credentials`/`NEEDS_CREDENTIALS` (FR-023), and the next fetch sends no credentials; same-origin changes keep them; resume refused while `needs_credentials` or the channel is archived; moving a channel requires FR-005 on the target, subscribes Feed Bot to a private target, and posts only new items there; `CHANNEL_FEED_UPDATED` has `changed_fields` and no secret values; `CHANNEL_FEED_DELETED`; seen items cascade on delete
- [X] T061 [P] [US3] Add `channel_feed` `update` (maintainer vs. non-maintainer payloads) and `remove` event cases to `zerver/tests/test_events.py`, including a channel move that sends `remove`/`add`/`update` to the right audiences
- [X] T062 [P] [US3] Test in `zerver/tests/test_channel_feed_fetch.py` that a feed keeps posting after its creator is deactivated, changes role or unsubscribes, and that `creator_id` stays set (FR-014)

### Implementation for User Story 3

- [X] T063 [US3] Implement `access_channel_feed_for_maintenance(user, feed_id)` and `can_maintain_channel_feed(user, feed)` (FR-021) in `zerver/lib/channel_feeds/access.py`, and switch `serialize_channel_feed`'s `can_maintain` and the `url`/`last_error_excerpt` visibility (data-model.md `ChannelFeed.url`, `ChannelFeed.last_error_excerpt`) over to it
- [X] T064 [US3] Implement `do_update_channel_feed(feed, acting_user, changes)` in `zerver/actions/channel_feeds.py` following data-model.md §1 "Edit rules": credential discard on an origin change of data-model.md `ChannelFeed.url` (setting `ChannelFeed.needs_credentials` and `ChannelFeed.pause_reason`); reset of data-model.md `ChannelFeed.etag`/`ChannelFeed.last_modified` on any URL change, never of seen items; the resume rules; a channel change with FR-005/FR-006; `CHANNEL_FEED_UPDATED` with `changed_fields`, old/new for non-secret fields and `credentials_changed`; and per-audience `update`/`add`/`remove` events
- [X] T065 [US3] Implement `do_delete_channel_feed(feed, acting_user)` in `zerver/actions/channel_feeds.py`, writing `CHANNEL_FEED_DELETED` and sending `remove` events; add the `remove` op to `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`
- [X] T066 [US3] Implement `PATCH /channel_feeds/{feed_id}` and `DELETE /channel_feeds/{feed_id}` in `zerver/views/channel_feeds.py` (shared write parameters + `paused` + `channel_id`), and accept `feed_id` on `POST /channel_feeds/preview` so stored credentials are used server-side without being echoed; register the routes in `zproject/urls.py`
- [X] T067 [US3] Document `PATCH`/`DELETE /channel_feeds/{feed_id}`, the `feed_id` preview parameter and the `channel_feed` `remove` event in `zerver/openapi/zulip.yaml`, and add to the `api_docs/unmerged.d/ZF-*.md` entry
- [X] T068 [US3] Create the **Feeds** tab in channel settings: `web/templates/stream_settings/stream_feeds.hbs` and `web/src/stream_settings_feeds.ts` with `ListWidget`, showing name, host (or full URL for maintainers), topic, interval, paused state and last fetch status, auth type, creator, and **Pause/Resume**, **Edit** and **Delete** for rows with `can_maintain`; add the tab to `web/templates/stream_settings/stream_settings.hbs` and `web/src/stream_edit.ts`; fetch `GET /channel_feeds?channel_id=` when the tab opens and update from `channel_feed` events
- [X] T069 [US3] Extend `web/src/channel_feed_modal.ts` and `web/templates/channel_feed_modal.hbs` with edit mode: the same fields as add (FR-020), credentials shown as "saved" (never prefilled), a warning that changing the site clears saved credentials, and a **Needs credentials** state; wire **Channel feeds** in the header ⋮ popover to open the Feeds tab. Add node tests to `web/tests/channel_feeds.test.cjs`
- [X] T070 [US3] Visually verify the channel **Feeds** tab and the edit modal (including needs-credentials and failure statuses) with the `visual-test` skill

**Checkpoint**: Feeds can be maintained by channel members.

---

## Phase 6: User Story 4 - Feed health is visible in the channel (Priority: P2)

**Goal**: After 3 consecutive failures, Feed Bot posts exactly one notice in the topic; after 7 days of failure the feed pauses and the notice is edited; success resets everything. Archived or inaccessible channels pause feeds (FR-013, edge cases).

**Independent Test**: Point a feed at a 404 address, force 3 fetches and see one notice; a 4th adds nothing; set `first_failure_at` 7 days back and force a fetch to see the pause, the edited notice and `CHANNEL_FEED_AUTO_PAUSED` (quickstart scenarios 4, 4a).

### Tests for User Story 4

- [X] T071 [P] [US4] Tests in `zerver/tests/test_channel_feed_fetch.py`: exactly one notice on the 3rd failure with HTTP status/connection error and a 500-character plain-text excerpt inside a `text` code fence (fence characters escaped); no notice on the 4th; 7 days → `paused`, `pause_reason=FAILING`, notice edited, `CHANNEL_FEED_AUTO_PAUSED`; success resets counters, so a later run posts a new notice; archiving the channel pauses its feeds with `CHANNEL_ARCHIVED` and unarchiving doesn't resume; Feed Bot unsubscribed from a private channel → `CHANNEL_INACCESSIBLE`

### Implementation for User Story 4

- [X] T072 [US4] Implement `post_health_notice(feed, result)` and `edit_health_notice_paused(feed)` in `zerver/lib/channel_feeds/posting.py`: plain-text excerpt (500 characters) in a fenced `text` block, edits via `do_update_message` as Feed Bot, and resume instructions (research R12)
- [X] T073 [US4] Extend `run_one_feed` in `zerver/lib/channel_feeds/runner.py` with failure handling: update data-model.md `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_at`, `ChannelFeed.last_error_excerpt` and `ChannelFeed.health_notice_message`; post on the 3rd failure; auto-pause per data-model.md `ChannelFeed.pause_reason` (`FAILING`) after 7 days with a `CHANNEL_FEED_AUTO_PAUSED` audit entry (acting user `None`); reset on success; and pause with `CHANNEL_INACCESSIBLE` when Feed Bot is no longer subscribed to a private channel
- [X] T074 [US4] Pause a channel's active feeds with `pause_reason=CHANNEL_ARCHIVED` (plus `CHANNEL_FEED_AUTO_PAUSED` audit entries and `update` events) in `do_deactivate_stream` in `zerver/actions/streams.py`, by calling a helper in `zerver/actions/channel_feeds.py`; unarchiving leaves them paused
- [X] T075 [US4] Show readable pause reasons and last-fetch statuses ("Failing", "Channel archived", "Needs credentials", …) in `web/src/stream_settings_feeds.ts`/`web/templates/stream_settings/stream_feeds.hbs`

**Checkpoint**: Feed failures are visible and bounded.

---

## Phase 7: User Story 5 - Intranet feeds (Priority: P2)

**Goal**: When the operator allows it, admins can mark a feed as on the company network, so it's fetched without Smokescreen through an IP-pinned adapter that blocks loopback, link-local and internal-service addresses (FR-027 – FR-029).

**Independent Test**: With `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK = True`, as `iago`, preview a blocked private-network URL, tick **This feed is on our company network** and see the preview work; as `hamlet` the option never appears and the API refuses it; a marked feed resolving to `127.0.0.1` gets `blocked_address` (quickstart scenario 5).

### Tests for User Story 5

- [X] T076 [P] [US5] Adapter tests in `zerver/tests/test_channel_feed_fetch.py` (DNS mocked with `mock.patch` on `socket.getaddrinfo`): private address allowed; `127.0.0.1`, `::1`, `169.254.169.254`, `fd00:ec2::254`, unspecified/multicast/reserved, `CHANNEL_FEEDS_COMPANY_NETWORK_DENY_RANGES` and internal service hosts → `BLOCKED_ADDRESS`; the connection is pinned to the vetted IP (rebinding between check and connect has no effect); TLS SNI/hostname kept; a redirect to a different host is refused; no proxy is used
- [X] T077 [P] [US5] API tests in `zerver/tests/test_channel_feeds.py`: `is_company_network` refused for non-admins and when the server setting is off; `company_network_available` in preview only for admins after `BLOCKED_ADDRESS`/`CONNECTION_ERROR`; a non-admin host change clears the mark and logs `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` with `reason="host_changed_by_non_admin"`; path/query changes keep it; `company_network_allowed` in `/register` is `false` for non-admins

### Implementation for User Story 5

- [X] T078 [US5] Implement `CompanyNetworkHTTPAdapter` in `zerver/lib/channel_feeds/company_network.py`: resolve with `socket.getaddrinfo`, reject the denied ranges (loopback, link-local, unspecified, multicast, reserved, `settings.CHANNEL_FEEDS_COMPANY_NETWORK_DENY_RANGES`, and resolved memcached/RabbitMQ/Redis/PostgreSQL/Smokescreen hosts), and pin the connection to the vetted IP while keeping the `Host` header and TLS `server_hostname`/`assert_hostname` (research R4)
- [X] T079 [US5] Use the adapter in `fetch_feed()` in `zerver/lib/channel_feeds/fetch.py` when data-model.md `ChannelFeed.is_company_network` is set: `proxies={}`, refuse redirects to a different host, and report `BLOCKED_ADDRESS`
- [X] T080 [US5] Enforce who may set data-model.md `ChannelFeed.is_company_network` (admins only, and only when `settings.CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK`) in `zerver/lib/channel_feeds/access.py`; in `do_update_channel_feed` in `zerver/actions/channel_feeds.py`, clear it when a non-admin changes the host (FR-028) and write `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`; return `company_network_available` from preview in `zerver/views/channel_feeds.py`; update `zerver/openapi/zulip.yaml` and the changelog entry
- [X] T081 [US5] Add the **This feed is on our company network** checkbox to `web/templates/channel_feed_modal.hbs`/`web/src/channel_feed_modal.ts` (offered only when the preview says `company_network_available`, and kept in the edit form for admins), and show the `zulip-icon-building` icon next to marked feeds in `web/templates/stream_settings/stream_feeds.hbs` (FR-029); visually verify both

**Checkpoint**: Intranet feeds work for administrators, with core protections intact.

---

## Phase 8: User Story 6 - Web-public channel feeds for anyone (Priority: P3)

**Goal**: Web-public channels and topics get an unsigned feed link that anyone can use, which shows only what a logged-out visitor would see (FR-037). Depends on US2.

**Independent Test**: With web-public channels enabled and `#Verona` web-public, copy its feed link, confirm no `u`/`sig`, and `curl` it without cookies (200); after making the channel non-web-public, it returns 404 (quickstart scenario 6).

### Tests for User Story 6

- [X] T082 [P] [US6] Tests in `zerver/tests/test_channel_feed_links.py`: unsigned web-public channel and topic links work, with `Cache-Control: public` and no author emails; 404 when the channel stops being web-public, when the realm disallows web-public access, and for any non-web-public narrow (`is/mentioned`, private channel); `api_by_ip` rate limiting; `POST /feed_links` returns `unsigned_url` only for web-public channel/topic narrows

### Implementation for User Story 6

- [X] T083 [US6] Handle unsigned requests in `zerver/lib/channel_feeds/feed_links.py` and `zerver/views/channel_feed_links.py`: serve only if `realm.allow_web_public_streams_access()` and the narrow passes `is_web_public_narrow()`/`is_spectator_compatible()` after `clean_narrow_for_web_public_api()`, querying with `is_web_public_query=True` and `api_by_ip` rate limiting; fill in `unsigned_url` in `POST /feed_links`; update `zerver/openapi/zulip.yaml`
- [X] T084 [US6] Offer the unsigned link in `web/src/feed_links.ts` for web-public channel/topic views (for example, a choice between "for me" and "public" links in the popover), and add node tests to `web/tests/feed_links.test.cjs`

**Checkpoint**: Web-public feeds work for people without accounts.

---

## Phase 9: User Story 7 - Organization settings and personal feed links (Priority: P3)

**Goal**: Admins set **Who can add feeds** and turn **Feed links** on or off; each user can reset their own feed links (FR-003, FR-035, FR-039).

**Independent Test**: Set **Who can add feeds** to Administrators and confirm `hamlet` gets "Insufficient permission" on preview; turn feed links off and confirm every link returns 404 and **Copy feed link** disappears; turn it back on and old links work again (quickstart scenarios 2e, 7).

### Tests for User Story 7

- [X] T085 [P] [US7] Tests in `zerver/tests/test_realm.py`: `PATCH /realm` for data-model.md `Realm.can_add_channel_feeds_group` (admin only; `role:everyone` refused; nobody allowed) and `Realm.enable_feed_links` (admin only); plus `realm` `update_dict` event cases in `zerver/tests/test_events.py`
- [X] T086 [P] [US7] Add `web/tests` coverage for settings rendering in the existing settings test modules (for example `web/tests/settings_org.test.cjs`)

### Implementation for User Story 7

- [X] T087 [US7] Make sure `PATCH /realm` in `zerver/views/realm.py` accepts `can_add_channel_feeds_group` and `enable_feed_links` through the existing group-setting and `property_types` paths, and document both, with their `realm` `update_dict` events, in `zerver/openapi/zulip.yaml` and the changelog entry
- [X] T088 [P] [US7] Add **Who can add feeds** and **Feed links** to `web/templates/settings/organization_permissions_admin.hbs`, wired in `web/src/settings_org.ts`/`web/src/settings_config.ts`/`web/src/group_permission_settings.ts`; handle their `realm` events in `web/src/server_events_dispatch.js` so **Copy feed link** and **Add a feed** show and hide live
- [X] T089 [P] [US7] Add a **Feeds** section with **Reset my feed links** (with a confirmation dialog) to `web/templates/settings/account_settings.hbs`, calling `POST /users/me/feed_links/reset` from `web/src/feed_links.ts`
- [X] T090 [US7] Visually verify the organization permission settings and **Personal settings → Feeds** with the `visual-test` skill

**Checkpoint**: All beta stories (US1–US7) work on their own.

---

## Phase 10: User Story 8 - Export and import feeds as OPML (Priority: P4, GA)

**Goal**: Admins download an OPML 2.0 file with no secrets, and import OPML into another organization, matching channels by name and falling back to a chosen channel (FR-040, FR-041).

**Independent Test**: As `iago`, export OPML from `zulip` and import it into `lear` with a fallback channel; the file has no credentials, the summary lists matched vs. fallback channels, and credentialed feeds come in paused with **Needs credentials** (quickstart scenario 8).

### Tests for User Story 8

- [X] T091 [P] [US8] Tests in a new `zerver/tests/test_channel_feeds_opml.py`: export content and `Content-Disposition`, with no username/password/header value; admin-only; import matching by channel name and fallback; credentialed feeds paused with `needs_credentials`; `is_company_network` never set; third-party OPML gets defaults; > 1 MB, > 500 outlines, malformed XML, DTD/entity payloads → "Invalid OPML file." and nothing created (one transaction); staggered `next_fetch_at`; the first fetch of an imported feed posts only the 3 newest

### Implementation for User Story 8

- [X] T092 [US8] Implement `export_opml(realm)` and `parse_opml(data)` in `zerver/lib/channel_feeds/opml.py`, using the `xmlns:zulip="https://zulip.com/ns/channel-feeds/1"` attributes from contracts/rest-api.md, `defusedxml.ElementTree` (DTDs/entities forbidden), and the 1 MB / 500-outline limits (research R16)
- [X] T093 [US8] Implement `do_import_channel_feeds(realm, acting_user, outlines, fallback_channel)` in `zerver/actions/channel_feeds.py`: all-or-nothing in one transaction; FR-005 on each target channel for the acting admin; data-model.md `ChannelFeed.needs_credentials`, `ChannelFeed.paused` and `ChannelFeed.pause_reason` (`NEEDS_CREDENTIALS`) set when the outline's auth isn't `none`; `ChannelFeed.is_company_network` always `False`; `ChannelFeed.next_fetch_at` staggered across the interval; a flag so the first fetch behaves as `initial`; audit entries and `add` events
- [X] T094 [US8] Implement `GET /channel_feeds/opml` and `POST /channel_feeds/opml` in `zerver/views/channel_feeds.py` (admins only), register them in `zproject/urls.py`, and document them in `zerver/openapi/zulip.yaml` with a changelog entry
- [X] T095 [US8] Create the **Organization settings → Channel feeds** section: `web/templates/settings/channel_feeds_admin.hbs` and `web/src/settings_channel_feeds.ts` (the all-feeds list via `GET /channel_feeds`, **Add feed**, **Export OPML**, **Import OPML** with a fallback-channel picker and an import summary); register it in `web/src/settings_sections.ts` and `web/templates/settings/admin_tab.hbs`; visually verify it

**Checkpoint**: OPML export and import work (GA).

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, coverage and final verification across all stories

- [X] T096 [P] Write the help-center article `starlight_help/src/content/docs/channel-feeds.mdx` (adding, previewing, maintaining, health notices, company-network feeds, credentials guidance recommending Header token over token-bearing URLs, "Migrating from the RSS bot"), following `docs/documentation/helpcenter.md`, and add it to the sidebar config
- [X] T097 [P] Write the help-center article `starlight_help/src/content/docs/feed-links.mdx` (copying links, `.atom` vs `.json`, what happens on access loss, resetting links, web-public links, turning links off)
- [X] T098 [P] Document **Who can add feeds** in `starlight_help/src/content/docs/channel-permissions.mdx`
- [X] T099 [P] Add a note linking to the channel-feeds article to the RSS integration listing in `zerver/lib/integrations.py` (research R18)
- [X] T100 [P] Document company-network feeds and their risks in `docs/production/securing-your-zulip-server.md`, and the new `channel_feeds` queue in `docs/subsystems/queuing.md`
- [X] T101 Run `./tools/test-backend --coverage` for `zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_fetch zerver.tests.test_channel_feed_links zerver.tests.test_channel_feeds_opml` and fill any gaps in the new modules under `zerver/lib/channel_feeds/` (use the `fix-backend-coverage` skill); run `./tools/test-js-with-node` (with the `debug-node-coverage` skill if needed)
- [X] T102 Do a security pass over SC-005 by grepping `zerver/` for `encrypted_username`, `encrypted_secret` and `feed_link_secret`: confirm they're read only in `zerver/lib/channel_feeds/fetch.py`, `crypto.py` and `feed_links.py`, and that `skip_stream_access_check=True` is used only in `zerver/lib/channel_feeds/posting.py`
- [X] T103 Run all end-to-end scenarios and the automated checks in `specs/001-channel-feeds/quickstart.md`, including `./tools/lint`, `./tools/test-migrations` and the `test_openapi`/`test_events`/`test_import_export`/`test_queue_worker` suites
- [X] T104 Run the `/self-review` skill's checklist and prepare the PR description (`/pr-description`), explicitly calling out the security-sensitive areas, the migrations, the new `feedparser` dependency and the new header ⋮ menu for maintainer review (plan.md "Complexity Tracking")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational.
  - US1 (P1) and US2 (P1) are independent of each other and can run in parallel.
  - US3, US4 and US5 (P2) depend on US1 (they extend the feed actions, runner, fetcher and modal).
    US3, US4 and US5 can then run in parallel, except that they touch some shared files (see below).
  - US6 (P3) depends on US2 (the feed-link endpoint).
  - US7 (P3) depends on Foundational only for its backend; its web UI hides controls added by US1 and US2, so do it after them.
  - US8 (P4, GA) depends on US1 (feed creation) and benefits from US3 (needs-credentials resume).
- **Polish (Final Phase)**: Depends on every story being shipped.

### User Story Dependencies

```text
Setup → Foundational ─┬─► US1 (P1, MVP) ─┬─► US3 (P2) ─┐
                      │                  ├─► US4 (P2)  ├─► US8 (P4, GA)
                      │                  └─► US5 (P2)  │
                      ├─► US2 (P1) ──────► US6 (P3)    │
                      └─► US7 (P3, after US1+US2 UI) ──┴─► Polish
```

### Shared files (serialize edits)

- `zerver/actions/channel_feeds.py`: US1 → US3 → US4/US5/US8
- `zerver/lib/channel_feeds/runner.py`: US1 → US4
- `zerver/lib/channel_feeds/fetch.py`: US1 → US5
- `zerver/lib/channel_feeds/access.py`: US1 → US3 → US5
- `web/src/channel_feed_modal.ts`: US1 → US3 → US5
- `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/ZF-*.md` entry: every story
- `zproject/urls.py`: US1, US2, US3, US8

### Within Each User Story

- Write the tests alongside the code and commit them together (`AGENTS.md`).
- Library modules (`zerver/lib/channel_feeds/`) before actions, actions before views, views before web UI.
- Backend API and OpenAPI docs in one commit; each web UI piece in its own commit after the backend it uses (plan "Delivery Phasing" step 8).
- Finish a story's checkpoint before moving to the next priority.

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001.
- Foundational: T011 and T013/T014/T015 in parallel with the model work (different files).
- US1: test tasks T017, T018, T021 and T022 (each in a different file), then `fetch.py` (T024), `parse.py` (T025) and `render.py` (T026) in parallel; ops wiring (T036) and the web client module (T039) in parallel with the views.
- US2: T043 and T047, then `feed_links.py` (T048) and `web/src/feed_links.ts` (T055).
- Tasks that share a file (for example the test modules or `zerver/openapi/zulip.yaml`) are deliberately not marked [P].
- US1 and US2 in parallel (separate modules: `channel_feeds.py` views vs. `channel_feed_links.py`).
- After US1: US3, US4 and US5 in parallel, serializing edits to the shared files above.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "Tests for fetch_feed() in zerver/tests/test_channel_feed_fetch.py"
Task: "API tests in zerver/tests/test_channel_feeds.py"
Task: "channel_feed event cases in zerver/tests/test_events.py"

# Launch the independent library modules together:
Task: "ChannelFeedSession and fetch_feed in zerver/lib/channel_feeds/fetch.py"
Task: "parse_feed in zerver/lib/channel_feeds/parse.py"
Task: "neutralize_feed_text and render_* in zerver/lib/channel_feeds/render.py"
```

## Parallel Example: User Story 2

```bash
Task: "Signature and access tests in zerver/tests/test_channel_feed_links.py"
Task: "Node tests in web/tests/feed_links.test.cjs"
Task: "sign/verify/parse_feed_link_narrow in zerver/lib/channel_feeds/feed_links.py"
Task: "Clipboard helper in web/src/feed_links.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL; blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run quickstart scenarios 1–1d and the US1 test modules.
5. Deploy or demo if ready.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → feeds in (MVP).
3. US2 → feeds out (also P1; can be developed in parallel with US1).
4. US3 + US4 → self-service maintenance and visible health.
5. US5 → intranet feeds.
6. US6 + US7 → web-public links and governance. **Beta complete (US1–US7).**
7. US8 → OPML at GA.

Each increment is a series of commits that can each be deployed on its own, with no regressions.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Then Developer A takes US1 → US3/US4, Developer B takes US2 → US6, and Developer C takes US5 after US1 lands, then US7.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- Every task that sets or validates a constrained field cites `data-model.md` and the exact `Entity.field`; data-model.md is the canonical source for those constraints.
- Never put credential values or `feed_link_secret` in logs, events, API responses, exports or audit entries (SC-005).
- Avoid vague tasks, edits to the same file in parallel, and cross-story dependencies that break independence.

### Implementation decisions

Decisions made during `/speckit-implement`, recorded here because nobody was available to answer
questions:

- **Migrations**: Split into `0819_channelfeed` (models), three-step
  `0820`–`0822` for `Realm.can_add_channel_feeds_group` (add nullable, backfill, make non-null,
  following the existing group-setting pattern), `0823_realm_enable_feed_links` and
  `0824_userprofile_feed_link_secret`. `./tools/test-migrations` reports the migrations consistent with the models.
- **`POST /feed_links`** takes `narrow_path` (the part of the web app URL after `#narrow/`), not
  a narrow JSON array. That way the signed path is exactly what the web app already has, and what
  the feed URL contains.
- **Feed link documents** never include author email addresses, even when visible to the reader,
  because feed readers routinely sync and share documents.
- **Feed link caching**: Message IDs are cached per narrow for 5 minutes; channel/topic narrows
  with public history share one cache entry ("shared" reader), everything else is cached per
  user. Access is always checked before the cache is consulted.
- **Scheduler**: `run_channel_feeds` sets `next_fetch_at` in the same transaction that publishes
  to the `channel_feeds` queue (via `queue_event_on_commit`), instead of a separate lease field.
- **OPML export** (`GET /channel_feeds/opml`) returns JSON `{"opml": "<document>"}`, not a
  `Content-Disposition` attachment, because Zulip's OpenAPI tooling requires JSON responses; the
  web app turns it into a downloaded `channel-feeds.opml` file.
- **OPML import** takes `fallback_channel_id` as a query parameter with the file in the multipart
  body, since `test_openapi` doesn't support documenting multipart fields; `validate_test_request`
  skips this one file-upload endpoint.
- **Header ⋮ menu** (T056): Added to `message_view_header.hbs` with a new
  `message_view_header_popover.ts` module (rather than `popover_menus.ts`), shown for any message
  view with narrow terms when feed links are enabled. Flag it for design review.
- **Channel settings Feeds tab** and the **Organization settings → Channel feeds** panel share
  `channel_feeds_ui.ts`/`channel_feeds/channel_feeds_table.hbs`; the list is a plain table that
  updates from `channel_feed` events (no `ListWidget`, since a channel has few feeds). Pause and
  resume use the `stop-circle`/`play-circle` icons, as there is no pause icon.
- **Reset my feed links** (T089) lives in **Account & privacy**, as a **Feeds** subsection after
  **API key**, shown only when feed links are enabled.
- **RSS integration note** (T099): The RSS bot's doc lives in python-zulip-api, so its listing in
  `zerver/lib/integrations.py` gets the secondary line "(or use channel feeds)"; the migration
  guidance is in `/help/channel-feeds#migrating-from-the-rss-bot`.
- **Help center**: `channel-feeds` and `feed-links` were added to the "Organization settings"
  sidebar group.
- **Coverage** (T101): Two defensive branches that could never run were removed rather than
  tested: the `None` case in `set_feed_credentials` (now asserted), and the
  `is_spectator_compatible` check in `is_web_public_feed_narrow` (the operator allowlist is
  stricter). All new backend modules are at 100% coverage. New UI-only modules were added to
  `EXEMPT_FILES` in `tools/test-js-with-node`, like other settings and popover modules.
- **Security pass** (T102): Credentials are encrypted in `zerver/actions/channel_feeds.py` and
  decrypted only in `zerver/lib/channel_feeds/fetch.py`; `feed_link_secret` is read only in
  `zerver/lib/channel_feeds/feed_links.py`; exports exclude all three fields.
  `skip_stream_access_check=True` is used in `zerver/lib/channel_feeds/posting.py` and, as
  before this feature, in `zerver/lib/outgoing_webhook.py`.
- **Visual verification** (T058, T070, T081, T090, T095): Done with Puppeteer at 1280px in the
  light theme: the header menu, feed link modal, add/edit modals, the Feeds tab with a live feed
  (pausing updates the row through events), the admin panel and import modal, organization
  permissions and account settings. Dark theme, narrow widths, RTL, and the company-network and
  needs-credentials states were not captured in screenshots; their behavior is covered by
  backend and node tests.
- **T104** (self-review and PR description): Not run, because this step must not commit or open
  a PR. Reviewers should note the security-sensitive areas (outgoing fetches, the
  company-network adapter, credential encryption, signed feed links), the six migrations, the new
  `feedparser` dependency and the new header ⋮ menu.
