---

description: "Task list for Channel Feeds (feeds in, feed links, OPML)"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD, but the project's
binding rules (AGENTS.md "Testing Requirements", plan gate G5) require
tests in the same commit as every server change and ~98% backend
coverage. Each story therefore has test tasks; write them alongside
the implementation they cover so every commit passes
`./tools/test-backend` / `./tools/test-js-with-node` on its own.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Decisions made while generating tasks** (nobody was available to ask):

- US1 and US2 are both P1 and independent. They keep the spec's order
  here, but plan.md's phasing (feeds out first) is equally valid; see
  "Implementation Strategy".
- Phase 2 (Foundational) holds the **feeds-in** foundation. US2 and
  US6 (feed links) do not depend on it and may start right after
  Phase 1.
- Lifecycle gating (server switch enforcement, plan downgrade, channel
  archive) is placed in the Polish phase because it cuts across
  US1/US3/US4 and is not an acceptance scenario of any single story.
- The RSS integration doc text lives in the external
  `python-zulip-api` package (`integrations/rss/doc.md`); this repo
  can only change the `rss` entry in `zerver/lib/integrations.py` and
  the help center. A follow-up PR to `python-zulip-api` is noted in T097.
- "Pause and discuss" items from plan.md (security review, migrations,
  UI naming R1, Feed Bot visibility) are surfaced in T101, not decided
  here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Zulip monorepo (plan.md "Project Structure"): server in `zerver/`,
`zproject/`; web app in `web/src/`, `web/templates/`, `web/styles/`;
tests in `zerver/tests/` and `web/tests/`; help center in
`starlight_help/src/content/docs/`; operator config in `puppet/`,
`scripts/`, `docs/production/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, secrets, dependencies and fixtures used by later phases

- [X] T001 Declare `python-dateutil` as a direct dependency in `pyproject.toml` (already locked transitively; confirm `uv.lock` gains no new package) per research.md R5
- [X] T002 [P] Add server settings `INCOMING_FEEDS_ENABLED`, `INCOMING_FEEDS_COMPANY_NETWORK_ENABLED`, `INCOMING_FEEDS_DENIED_NETWORKS` and `FEED_BOT = "feed-bot@zulip.com"` to `zproject/default_settings.py` (data-model.md §7), and rate-limit domains `incoming_feed_preview_by_user` `[(60, 10), (3600, 60)]` and `feed_links_by_ip` `[(60, 60)]` to `DEFAULT_RATE_LIMITING_RULES` (research.md R13)
- [X] T003 [P] In `zproject/computed_settings.py`, force `INCOMING_FEEDS_COMPANY_NETWORK_ENABLED = False` when `CORPORATE_ENABLED` (FR-028), and load `INCOMING_FEEDS_CREDENTIALS_KEY = get_secret("incoming_feeds_credentials_key")` (research.md R8)
- [X] T004 [P] Generate `incoming_feeds_credentials_key` (32 random bytes, base64) in `scripts/setup/generate_secrets.py` for new installs, upgrades and the dev/test secrets
- [X] T005 [P] Document the three operator settings and the rate-limit override example in `zproject/prod_settings_template.py`, using the wording in contracts/server-configuration.md
- [X] T006 [P] Create feed fixtures in `zerver/tests/fixtures/incoming_feeds/`: `rss2.xml`, `rss091_doctype.xml`, `rdf.xml`, `atom.xml`, `feed.json` (JSON Feed 1.1), `feed_v1_0.json`, `twentyfive_items.xml`, `mentions.xml` (`@**all**`, user and group mentions), `billion_laughs.xml`, `external_entity.xml`, `no_guid_no_link.xml`, `script_summary.xml`, `login_page.html` (quickstart.md prerequisites)

---

## Phase 2: Foundational (Blocking Prerequisites for feeds in)

**Purpose**: Prep commits and schema that US1, US3, US4, US5 and US7 all build on

**⚠️ CRITICAL**: No feeds-in story (US1, US3, US4, US5, US7) can begin until this phase is complete. US2 and US6 (feed links) do **not** depend on this phase.

### Prep commit: `silence_mentions` rendering option (independently useful)

- [X] T007 Add keyword-only `silence_mentions: bool = False` to the Markdown engine in `zerver/lib/markdown/__init__.py` so `UserMentionPattern`, `UserGroupMentionPattern` and wildcard (channel/topic-wide) mentions render as silent and record no mentions (research.md R6, FR-013)
- [X] T008 Thread `silence_mentions` (and the existing `no_previews` behaviour) through `render_message_markdown` in `zerver/lib/message.py` and `check_message` / `internal_prep_stream_message` / `internal_send_stream_message` in `zerver/actions/message_send.py`
- [X] T009 [P] Tests in `zerver/tests/test_markdown.py` and `zerver/tests/test_message_send.py`: `@**all**`, `@**topic**`, user and group mentions sent with `silence_mentions=True` produce no `mentions_*` flags, no unread mention, and no notifications

### Prep commit: Feed Bot as a realm internal bot (independently useful)

- [X] T010 Add Feed Bot to `REALM_INTERNAL_BOTS` in `zproject/computed_settings.py` (`var_name: "FEED_BOT"`, `email_template: "feed-bot@%s"`, `name: "Feed Bot"`) and define `FEED_BOT` in `zproject/dev_settings.py`/`zproject/test_extra_settings.py` if those override bot emails (data-model.md §5, research.md R2)
- [X] T011 Data migration in `zerver/migrations/NNNN_create_feed_bot.py` creating a self-owned `DEFAULT_BOT` Feed Bot per existing realm, inlining the `setup_realm_internal_bots` logic from `zerver/lib/onboarding.py` (migrations must not import app code)
- [X] T012 [P] Tests in `zerver/tests/test_realm.py` (or `test_onboarding.py`): new realms get Feed Bot; `get_system_bot(settings.FEED_BOT, realm.id)` returns the realm's bot; regenerate `zerver/lib/test_fixtures.py` hashes as needed

### Feeds-in schema and shared helpers

- [X] T013 Create `zerver/models/incoming_feeds.py` with `IncomingFeed` (all fields, enums `IntervalEnum`, `AuthType`, `PausedReason`, `FetchStatus`, `MAX_NAME_LENGTH`, indexes and `CheckConstraint`s exactly as data-model.md §1 `IncomingFeed.*`) and `IncomingFeedItem` (data-model.md §2 `IncomingFeedItem.item_key_hash`, `IncomingFeedItem.message`, unique `(feed, item_key_hash)`); re-export both from `zerver/models/__init__.py`
- [X] T014 Schema migration `zerver/migrations/NNNN_incomingfeed.py` for both tables (generated with `./manage.py makemigrations`, then checked by hand)
- [X] T015 Add `can_add_incoming_feeds_group` to `Realm` and `Realm.REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py` per data-model.md §4 `Realm.can_add_incoming_feeds_group`, plus `Realm.incoming_feeds_available()` (False for `PLAN_TYPE_LIMITED` or when `INCOMING_FEEDS_ENABLED` is off; research.md R15)
- [X] T016 Migrations for `Realm.can_add_incoming_feeds_group` in `zerver/migrations/` using the add-nullable → backfill `role:members` → non-null pattern of earlier realm group-setting migrations
- [X] T017 [P] Add `INCOMING_FEED_CREATED=950`, `INCOMING_FEED_UPDATED=951`, `INCOMING_FEED_DELETED=952`, `INCOMING_FEED_COMPANY_NETWORK_CHANGED=953` to `AuditLogEventType` in `zerver/models/realm_audit_logs.py` (data-model.md §6)
- [X] T018 [P] Create `zerver/lib/incoming_feeds/__init__.py` and `zerver/lib/incoming_feeds/urls.py` with `validate_feed_url` (data-model.md §1 `IncomingFeed.url`; rejects userinfo with the Basic-auth hint per FR-001), `redact_feed_url` (every query value → `•••`, fragment dropped; the only way an address leaves the server, research.md R9), `url_has_hidden_values` and `origin()` (`scheme://host:port`)
- [X] T019 [P] Create `zerver/lib/incoming_feeds/permissions.py` with `check_can_add_incoming_feed_to_channel`, `can_maintain_incoming_feed`, `check_incoming_feed_edit_allowed` and `can_see_incoming_feed`, reusing `access_stream_common(require_content_access=True)` and `access_stream_for_send_message` from `zerver/lib/streams.py` (research.md R10, FR-004/005/017/018/023/029)
- [X] T020 Create `zerver/lib/incoming_feeds/serialize.py` building the Feed object of contracts/incoming-feeds-api.md (single redaction point; never `encrypted_secret`, `secret_origin`, `etag`, `last_modified` or unredacted `url`; derived `url_host`, `url_has_hidden_values`, `has_secret`; `can_maintain` only for API responses)
- [X] T021 [P] Unit tests for T018–T020 in `zerver/tests/test_incoming_feeds.py` (URL validation/redaction/origin cases; permission predicates for owner, admin, creator, subscriber, non-subscriber, guest, announcement-only channel; serializer omits secret fields)
- [X] T022 Register the `incoming_feeds` queue: add worker name to `puppet/zulip/manifests/app_frontend_base.pp` queue list and confirm `tools/run-dev`'s queue processor picks it up (worker code itself in T034)

**Checkpoint**: Foundation ready - feeds-in stories can begin. `./tools/test-migrations` and `./tools/lint` pass.

---

## Phase 3: User Story 1 - Add a feed to a channel topic (Priority: P1) 🎯 MVP

**Goal**: A user in "Who can add feeds" adds a public RSS/Atom/JSON Feed to a channel topic with preview; Feed Bot posts the 3 newest items, then new items each interval.

**Independent Test**: Quickstart Scenario 1: add `rss2.xml` as Hamlet with preview, see exactly 3 Feed Bot messages, add 2 items and trigger a fetch, see exactly those 2; 25 new items → 10 + "and 15 more"; mentions are inert; Polonius gets no menu and a rejected API call.

### Tests for User Story 1

- [X] T023 [P] [US1] Parser tests in `zerver/tests/test_incoming_feeds_parse.py`: RSS 0.91 (DOCTYPE without entities)/1.0 RDF/2.0, Atom 1.0, JSON Feed 1.0/1.1; item-key fallback guid/id → link → hash(title, date) (FR-002); `billion_laughs.xml`/`external_entity.xml` rejected without evaluation; format detection ignores Content-Type
- [X] T024 [P] [US1] Formatting tests in `zerver/tests/test_incoming_feeds_parse.py` (or a `test_incoming_feeds_format` class in the same file): Appendix B item layout incl. missing title/link/author/date variants, `[`/`]` in titles, 200-char titles, 1,000-char word-boundary summary truncation with "…", `script_summary.xml` leaves no active HTML, topic template `{feed}`/`{author}`/empty fallback/truncation, "…and N more" message (contracts/feed-bot-messages.md)
- [X] T025 [P] [US1] Fetch tests in `zerver/tests/test_incoming_feeds_fetch.py` using `responses`: uses `OutgoingSession` proxy settings, 10 s deadline, 2 MB decoded cap (gzip bomb), ≤5 redirects (6th fails), conditional request headers sent and 304 → success with no posts, 301/308 address update rules (Edge Cases), Basic/Header credentials sent only to stored origin and stripped on cross-origin hops (FR-027)
- [X] T026 [P] [US1] API/action tests in `zerver/tests/test_incoming_feeds.py`: `POST /incoming_feeds` success (audit `INCOMING_FEED_CREATED`, `add` event, Feed Bot subscribed to private channel FR-007), rejected for non-group user (US1-4), announcement-only channel (US1-6), channel without content access; `POST /incoming_feeds/preview` success (3 items), parse error with 2,000-char `body_excerpt` (US1-3), rate limit 429; `GET /incoming_feeds` visibility (FR-023); `auth_secret` without credentials key rejected (FR-025); forbidden header names (FR-027); embedded userinfo rejected (FR-001)
- [X] T027 [P] [US1] Worker/scheduler tests in `zerver/tests/test_incoming_feeds_fetch.py`: first fetch posts 3 newest and records the rest as seen (FR-008, US1-1); later fetch posts only new items in publication order (US1-2); 25 new → 10 + summary (US1-8, FR-014); `mentions.xml` produces no mention flags (US1-7); running the worker twice on the same payload posts nothing twice (SC-003); scheduler selects only due unpaused feeds, advances `next_fetch_time` before enqueueing, and is a no-op when `INCOMING_FEEDS_ENABLED=False`
- [X] T028 [P] [US1] Event schema tests for `incoming_feed` `add` and register key `incoming_feeds` in `zerver/tests/test_events.py`; realm `update_dict` for `can_add_incoming_feeds_group` covered by existing group-setting tests (extend if needed)

### Implementation for User Story 1

- [X] T029 [P] [US1] Implement `zerver/lib/incoming_feeds/parse.py`: `ParsedFeed`/`ParsedFeedItem`, `defusedxml.ElementTree.fromstring` for XML, `orjson` + version check for JSON Feed, dates via `email.utils.parsedate_to_datetime` and `dateutil.parser.isoparse`, item keys per FR-002 hashed with SHA-256 for data-model.md `IncomingFeedItem.item_key_hash` (research.md R5)
- [X] T030 [P] [US1] Implement `zerver/lib/incoming_feeds/format.py`: item message, "and N more" message and topic rendering per contracts/feed-bot-messages.md, summary via `convert_html_to_markdown` truncated after conversion; topic result bounded by data-model.md `IncomingFeed.topic_template`; strings translated with `override_language(realm.default_language)`
- [X] T031 [US1] Implement `zerver/lib/incoming_feeds/fetch.py`: `IncomingFeedSession(OutgoingSession)` with `role="incoming_feed"`, `max_retries=0`, `ZulipFeedFetcher/<version>` UA; one `fetch_incoming_feed(...)` entry point used by both preview and worker with manual redirect loop, whole-fetch 10 s deadline, `stream=True` 2 MB+1 decoded cap, conditional headers from data-model.md `IncomingFeed.etag`/`IncomingFeed.last_modified`, credential stripping on cross-origin hops, returning a result object whose status maps to data-model.md `IncomingFeed.last_fetch_status` (research.md R4 items 1–3)
- [X] T032 [US1] Implement `zerver/lib/incoming_feeds/credentials.py`: AES-256-GCM encrypt/decrypt with random 96-bit nonce and AD = feed id + origin, stored as data-model.md `IncomingFeed.encrypted_secret` bound to `IncomingFeed.secret_origin`; clear `JsonableError` when `settings.INCOMING_FEEDS_CREDENTIALS_KEY` is missing (research.md R8, FR-025); validate data-model.md `IncomingFeed.auth_header_name` against `FORBIDDEN_AUTH_HEADER_NAMES` and `IncomingFeed.auth_username` length
- [X] T033 [US1] Implement `zerver/actions/incoming_feeds.py`: `do_create_incoming_feed` (validates data-model.md `IncomingFeed.name`, `IncomingFeed.interval_minutes`, `IncomingFeed.auth_type`; sets `IncomingFeed.creator`, `IncomingFeed.next_fetch_time=now`, `IncomingFeed.posted_initial_items=False`; subscribes Feed Bot to private channels; audit `INCOMING_FEED_CREATED` with redacted URL; `send_event_on_commit` `add` to `incoming_feed_visible_user_ids(feed)`; enqueue immediate fetch) and `process_incoming_feed_fetch_result` (row lock `SELECT … FOR UPDATE`, per-item insert-then-send with `IncomingFeedItem` unique constraint, FR-008 first-fetch rule, FR-014 10-item cap + summary, Feed Bot sends via `internal_send_stream_message(..., silence_mentions=True)` with no previews, `CANNOT_POST` on send-permission failure, update `last_fetch_*`; research.md R7)
- [X] T034 [US1] Implement queue worker `zerver/worker/incoming_feeds.py` (`@assign_queue("incoming_feeds")` `QueueProcessingWorker`: load feed, skip if paused/unavailable, decrypt secret just before the fetch, call T031 → T029 → T033)
- [X] T035 [US1] Implement `zerver/management/commands/schedule_incoming_feed_fetches.py`: minute loop selecting `paused=False AND next_fetch_time <= now()` with `FOR UPDATE SKIP LOCKED` via the `zerver_incomingfeed_due` index, advance `next_fetch_time` by data-model.md `IncomingFeed.interval_minutes`, enqueue `{"incoming_feed_id": id}`; skip when `INCOMING_FEEDS_ENABLED` is off or `realm.incoming_feeds_available()` is false (research.md R3)
- [X] T036 [US1] Wire the scheduler into operations: `[program:zulip_schedule_incoming_feed_fetches]` in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, its log in `puppet/zulip/templates/logrotate/zulip.template.erb`, `scripts/stop-server`, `scripts/restart-server`, and `tools/run-dev` (mirroring `deliver_scheduled_messages`)
- [X] T037 [US1] Implement views in `zerver/views/incoming_feeds.py` with `typed_endpoint`: `GET /incoming_feeds` (optional `channel_id`), `POST /incoming_feeds/preview` (rate-limited `incoming_feed_preview_by_user`; uses the same `fetch_incoming_feed`; renders ≤3 items exactly as posted; parse-error branch returns inert 2,000-char `body_excerpt`), `POST /incoming_feeds`; common errors per contracts/incoming-feeds-api.md; register routes in `zproject/urls.py`
- [X] T038 [US1] Events and register data: `incoming_feed` event types in `zerver/lib/event_types.py`; `fetch_initial_state_data` keys `incoming_feeds` (visible feeds), `server_incoming_feeds_enabled`, `server_incoming_feeds_company_network_enabled`, `realm_incoming_feeds_available`, `max_incoming_feed_name_length` and `apply_event` handling in `zerver/lib/events.py`; `incoming_feed_visible_user_ids` in `zerver/lib/incoming_feeds/permissions.py` (contracts/events.md)
- [X] T039 [US1] Document `GET /incoming_feeds`, `POST /incoming_feeds/preview`, `POST /incoming_feeds`, the Feed object, `incoming_feed` events, new register keys and `realm_can_add_incoming_feeds_group` in `zerver/openapi/zulip.yaml`, with a `ZF-` placeholder changelog entry under `api_docs/unmerged.d/` per `.claude/rules/api-changelog.md`
- [X] T040 [P] [US1] Web state module `web/src/incoming_feeds.ts` (feeds keyed by id from `state_data`, `can_maintain` client-side computation for display) plus zod schemas in `web/src/state_data.ts` and `web/src/server_event_types.ts`; dispatch `incoming_feed` events in `web/src/server_events_dispatch.js`
- [X] T041 [US1] Add-feed modal `web/src/incoming_feeds_ui.ts` + `web/templates/incoming_feeds/incoming_feed_form_modal.hbs`: address, channel picker limited to channels passing FR-005 via `stream_data` helpers, topic (default from preview `suggested_topic`), interval, authentication fields, **Preview** showing rendered items or HTTP status + `body_excerpt` inserted as text (never HTML)
- [X] T042 [US1] Add **Add a feed** to the channel popover (`web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`, `web/src/stream_popover.ts`), shown only when `realm_incoming_feeds_available`, user in `realm_can_add_incoming_feeds_group`, and the channel passes FR-005
- [X] T043 [US1] Add the "Who can add feeds" group setting to Organization permissions in `web/src/settings_config.ts` / `web/src/settings_org.ts` and the corresponding template (follows existing realm group-permission settings)
- [X] T044 [P] [US1] Node tests `web/tests/incoming_feeds.test.cjs` (state, event handling, add-feed visibility predicate) and extend `web/tests/dispatch.test.cjs` with `incoming_feed` add/update/remove
- [X] T045 [US1] Help center article `starlight_help/src/content/docs/add-a-feed-to-a-channel.mdx` (adding, preview, polling interval, what gets posted, permissions), sidebar entry, and a disambiguation link from `starlight_help/src/content/docs/channel-feed.mdx`; follow `docs/documentation/helpcenter.md`
- [X] T046 [US1] Visual verification with `/visual-test` of the add-feed modal (preview success and raw-response error) and channel popover item in light/dark themes, narrow/wide windows, long-string language

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart Scenario 1).

---

## Phase 4: User Story 2 - Feed link for any view (Priority: P1)

**Goal**: Every narrow has a personal, server-signed Atom/JSON Feed link that works without a session and always reflects current access.

**Independent Test**: Quickstart Scenario 2 steps 1–8 and 10: copy links for @-mentions, a topic and a private channel; fetch with `curl` and no cookies; verify formats, 304, 404 parity, rename/move survival, lost-access behaviour, reset, deactivate/reactivate, and cross-user cache isolation.

**Depends on**: Phase 1 only (T002 rate-limit domain). Not on Phase 2.

### Tests for User Story 2

- [X] T047 [P] [US2] Signing tests in `zerver/tests/test_feed_links.py`: signature encoding (versioned, NUL-separated, 128-bit base64url), suffix not signed, `hmac.compare_digest` used, altered sig / changed `u` / unknown user / other-realm user / deactivated user / deactivated realm all return byte-identical 404 (US2-7, FR-038)
- [X] T048 [P] [US2] Content tests in `zerver/tests/test_feed_links.py`: channel, topic (with `with/`), `is/mentioned`, `is/starred`, DM, group DM and search narrows return ≤50 newest accessible messages newest first with rendered content, sender name/avatar, timestamp and message link (US2-2); Atom and JSON Feed 1.1 bodies validate against contracts/feed-links.md; session cookie ignored (FR-035); unparseable narrow with valid sig → 200 empty feed
- [X] T049 [P] [US2] Access tests in `zerver/tests/test_feed_links.py`: channel rename and topic move/rename keep the topic link working (US2-3, SC-006); unsubscribed from private channel → 200 without newer messages, protected history respected (US2-4); member demoted to guest sees only guest-readable messages (US2-5); muted users handled as in the web app; edits/deletes visible after cache TTL (US2-10, FR-042)
- [X] T050 [P] [US2] Cache tests in `zerver/tests/test_feed_links.py`: two users' `is/mentioned` links get distinct personal keys (US2-6); shared channel key used only for users with full history access and no relevant muting; keys include realm id; access checked before every cache read; `ETag`/`If-None-Match` → 304; rate limit → 429 with `Retry-After` (FR-041, FR-043)
- [X] T051 [P] [US2] Lifecycle tests in `zerver/tests/test_feed_links.py` / `zerver/tests/test_audit_log.py`: `POST /users/me/feed_links/reset` invalidates old links and writes `USER_FEED_LINKS_RESET` (US2-8, FR-039); `do_deactivate_user` then reactivate leaves old links 404 (US2-9); `do_reactivate_realm` rotates all users' secrets; `POST /feed_links` never returns the secret (FR-034)

### Implementation for User Story 2

- [X] T052 [US2] Add `UserProfile.feed_link_secret` in `zerver/models/users.py` per data-model.md §3 `UserProfile.feed_link_secret` with a `generate_feed_link_secret` default, and `AuditLogEventType.USER_FEED_LINKS_RESET = 136` in `zerver/models/realm_audit_logs.py`
- [X] T053 [US2] Migrations in `zerver/migrations/` for `feed_link_secret`: add nullable → batched random backfill → non-null (data-model.md §3)
- [X] T054 [US2] Exclude `feed_link_secret` from realm export alongside `api_key` in `zerver/lib/export.py`, and generate a fresh secret per imported user in `zerver/lib/import_realm.py` (data-model.md §9)
- [X] T055 [US2] Implement `zerver/lib/feed_links.py`: `sign_feed_link` / `verify_feed_link_signature` (contracts/feed-links.md §2), `build_feed_link_urls(user, narrow_path)`, narrow parsing with `zerver/lib/url_decoding.parse_narrow_url` (drop `near`/`id`, resolve `with` via `update_narrow_terms_containing_with_operator`), message selection with `zerver/lib/narrow.fetch_messages(anchor="newest", num_before=50, num_after=0)` + `zerver/lib/message.messages_for_ids` using the linked user's settings, cache key builders (shared channel/topic vs personal, research.md R12) with 5-minute `cache_get`/`cache_set`
- [X] T056 [US2] Atom template `templates/zerver/feed_links/feed.atom.xml` (Jinja2, autoescaped) and JSON Feed 1.1 rendering via `orjson` in `zerver/lib/feed_links.py`, with absolute image/avatar URLs and `message_link_url` links; sender display honouring name/email visibility
- [X] T057 [US2] Actions in `zerver/actions/feed_links.py`: `do_reset_feed_link_secret(user, *, acting_user)` with audit log; call a secret rotation from `do_deactivate_user` in `zerver/actions/users.py` and for all users from `do_reactivate_realm` in `zerver/actions/realm_settings.py` (FR-037)
- [X] T058 [US2] Views in `zerver/views/feed_links.py`: `POST /feed_links` (`narrow_path` → `{url, anonymous_url?}`; `anonymous_url` added by US6), `POST /users/me/feed_links/reset`, and unauthenticated `GET /feed/<path:narrow_path>.(atom|json)` (IP rate limit `feed_links_by_ip` → realm from host → user by id in realm → signature → access → cache → render; headers `Content-Type`, `Cache-Control: private, max-age=300`, `ETag`, `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`; fixed 404 body); register in `zproject/urls.py` outside `/json` and `/api`, ignoring `request.user`
- [X] T059 [US2] Document `POST /feed_links` and `POST /users/me/feed_links/reset` in `zerver/openapi/zulip.yaml` with a changelog entry in `api_docs/unmerged.d/`; describe the `/feed/` URL family in the endpoint description
- [X] T060 [P] [US2] Web `web/src/feed_links.ts`: request a link for the current narrow (narrow path from `web/src/hash_util.ts`, topic views include `with/<latest message id>`), copy to clipboard, success/failure feedback
- [X] T061 [US2] Add **Copy feed link** to channel and topic popovers (`left_sidebar_stream_actions_popover.hbs`, `left_sidebar_topic_actions_popover.hbs`, `web/src/stream_popover.ts`, `web/src/topic_popover.ts`), view popovers for @-mentions/starred (`web/src/left_sidebar_navigation_area_popovers.ts` and their templates), and the message view header menu for DM, group DM and search narrows (`web/src/message_view_header.ts`) — only for views the user can open (FR-032)
- [X] T062 [US2] Personal settings → Feeds section with **Reset my feed links** (confirmation dialog) in `web/src/settings_account.ts` (or a new section registered in `web/src/settings_sections.ts`) and `web/templates/settings/account_settings.hbs`
- [X] T063 [P] [US2] Node tests `web/tests/feed_links.test.cjs` (narrow-path construction incl. topic `with/`, menu-item visibility)
- [X] T064 [US2] Help center article `starlight_help/src/content/docs/feed-links.mdx` (copy a feed link, what it contains, formats, access changes, reset) plus sidebar entry
- [X] T065 [US2] Visual verification with `/visual-test` of every menu with **Copy feed link** and Personal settings → Feeds in light/dark themes, narrow/wide windows, long-string language

**Checkpoint**: User Stories 1 and 2 each work independently.

---

## Phase 5: User Story 3 - Channel members maintain feeds (Priority: P2)

**Goal**: Any channel subscriber who can post there (plus admins and the still-eligible creator) can see, pause, resume, rename, retopic, re-interval, re-address or move a feed without reposts; credentials stay bound to their origin.

**Independent Test**: Quickstart Scenario 3: Iago adds a header-auth feed; Hamlet (not creator) pauses/renames/retopics/resumes with no reposts; changing to a different origin clears the secret and pauses `needs_secret`; no secret or hidden query value appears in API, events, logs or export.

**Depends on**: Phase 2 and US1 (T029–T038).

### Tests for User Story 3

- [X] T066 [P] [US3] PATCH/DELETE tests in `zerver/tests/test_incoming_feeds.py`: maintainer matrix (admin, active eligible creator, subscriber-who-can-post, non-subscriber, deactivated creator, guest) per FR-017 (US3-1, US3-5); `url`/`auth_*`/`channel_id` require group membership and destination FR-005 (US3-6, FR-018); address/channel change keeps item history and posts nothing again (US3-2, SC-003); origin change clears secret and sets `needs_secret` unless a new secret is supplied (US3-3, FR-021); resume rules per data-model.md state transitions; feed keeps running after creator deactivation/role change/unsubscribe (US3-4, FR-016); audit `INCOMING_FEED_UPDATED` lists changed field names only; `update`/`remove`/`add` events on channel move
- [X] T067 [P] [US3] Secret-leak test in `zerver/tests/test_incoming_feeds.py`: seed a feed with a known secret and token-bearing query string; assert the strings appear in no API response, event, audit-log row, captured log output, or realm export (US3-7, FR-024, FR-026, SC-004)

### Implementation for User Story 3

- [X] T068 [US3] Add `do_update_incoming_feed` and `do_delete_incoming_feed` to `zerver/actions/incoming_feeds.py`: field-level checks via `check_incoming_feed_edit_allowed`; on `url` change clear data-model.md `IncomingFeed.etag`/`IncomingFeed.last_modified` and set `IncomingFeed.next_fetch_time=now`; on origin change clear `IncomingFeed.encrypted_secret`/`IncomingFeed.secret_origin` and set `IncomingFeed.paused_reason` NEEDS_SECRET when required; resume semantics per data-model.md §1 state transitions; preserve `IncomingFeed.creator` and `IncomingFeed.date_created` (FR-020); subscribe Feed Bot on move to a private channel; audit `INCOMING_FEED_UPDATED`/`INCOMING_FEED_DELETED`; events with visibility diff on channel move (contracts/events.md); status-category-only fetch-state `update` events from `process_incoming_feed_fetch_result`
- [X] T069 [US3] Add `PATCH /incoming_feeds/{incoming_feed_id}` (incl. `paused`) and `DELETE /incoming_feeds/{incoming_feed_id}` to `zerver/views/incoming_feeds.py` and `zproject/urls.py`; let `POST /incoming_feeds/preview` accept `incoming_feed_id` and reuse the stored secret only when the origin is unchanged
- [X] T070 [US3] Document PATCH/DELETE, preview's `incoming_feed_id` and the `update`/`remove` events in `zerver/openapi/zulip.yaml`; extend the `api_docs/unmerged.d/` changelog entry
- [X] T071 [P] [US3] Event schema tests for `incoming_feed` `update` and `remove` in `zerver/tests/test_events.py`
- [X] T072 [US3] Channel settings **Feeds** tab: `web/templates/stream_settings/stream_feeds.hbs` and wiring in `web/src/stream_settings_ui.ts` / `stream_settings.hbs` listing name, address host, topic, last fetch status, creator and company-network building icon (FR-022), with pause/resume/edit/delete actions gated on `can_maintain`; refetch `GET /incoming_feeds?channel_id=` when opened (research.md R18)
- [X] T073 [US3] Edit mode of the feed modal in `web/src/incoming_feeds_ui.ts`: "a secret is set" indicator without showing it (US3-7), explanation when `url_has_hidden_values`, whole-address replacement, warning that changing the host discards credentials
- [X] T074 [US3] Organization settings → **Channel feeds** panel `web/src/settings_incoming_feeds.ts` + `web/templates/settings/admin_incoming_feeds.hbs`, registered in `web/src/settings_sections.ts`/`web/src/admin.ts` (pattern: `settings_folders.ts`), listing all visible feeds; **Channel feeds** entry in the channel popover
- [X] T075 [P] [US3] Extend `web/tests/incoming_feeds.test.cjs` for update/remove handling and maintain-action visibility
- [X] T076 [US3] Extend `starlight_help/src/content/docs/add-a-feed-to-a-channel.mdx` with maintaining feeds (who can edit, pause/resume, changing address and credentials)
- [X] T077 [US3] Visual verification with `/visual-test` of the Feeds tab, Organization → Channel feeds panel and edit modal (light/dark, narrow/wide, long-string language)

**Checkpoint**: Feeds can be maintained by channel members with no reposts or secret leaks.

---

## Phase 6: User Story 4 - Feed health notices (Priority: P2)

**Goal**: One inert notice after 3 consecutive failures; auto-pause and notice edit after 7 days; success resets.

**Independent Test**: Quickstart Scenario 4: point a feed at a missing address, trigger 3 fetches → one notice; 4th → none; backdate the run start 8 days → paused + notice edited; fix → count resets.

**Depends on**: Phase 2 and US1.

### Tests for User Story 4

- [X] T078 [P] [US4] Tests in `zerver/tests/test_incoming_feeds_fetch.py`: exactly one notice on the 3rd consecutive failure with status line and 500-char excerpt fenced via `get_unused_fence` (excerpt containing ``` and `@**all**` stays inert) (US4-1); no notice on 4th+; ≥7 days since `failure_run_started_at` → `paused_reason=failing` and notice edited (US4-2); deleted notice → pause still happens; success resets and a new run of 3 posts a new notice (US4-3); `CANNOT_POST` counts as failure without posting

### Implementation for User Story 4

- [X] T079 [US4] Implement health-notice formatting in `zerver/lib/incoming_feeds/format.py` (notice and paused addendum per contracts/feed-bot-messages.md, using `wrap_in_code_block`, redacted host only)
- [X] T080 [US4] Extend `process_incoming_feed_fetch_result` in `zerver/actions/incoming_feeds.py` to maintain data-model.md `IncomingFeed.consecutive_failures`, `IncomingFeed.failure_run_started_at`, `IncomingFeed.failure_notice_message`, `IncomingFeed.last_fetch_error`; post the notice at 3; on ≥7 days pause with `IncomingFeed.paused_reason` FAILING and edit the notice as Feed Bot via `do_update_message` in `zerver/actions/message_edit.py` (or a small `do_edit_feed_bot_notice` wrapper if no content-only bot entry point fits; research.md R14)
- [X] T081 [US4] Show last fetch status/error and failing state in the Feeds tab and org panel (`web/templates/stream_settings/stream_feeds.hbs`, `web/src/settings_incoming_feeds.ts`)
- [X] T082 [US4] Add a troubleshooting section (notices, statuses, auto-pause, "Feed Bot can't post in this channel") to `starlight_help/src/content/docs/add-a-feed-to-a-channel.mdx`

**Checkpoint**: Failing feeds become visible within 3 intervals (SC-008).

---

## Phase 7: User Story 5 - Company-network (intranet) feeds (Priority: P2)

**Goal**: On self-hosted servers whose operator enabled it, owners/admins can mark feeds as company-network; they bypass Smokescreen but never reach loopback, link-local/metadata or Zulip-internal services.

**Independent Test**: Quickstart Scenario 5: off by default (no option, API 400); with the setting on, Iago marks a feed (audit logged); `127.0.0.1`, `[::1]`, `169.254.169.254` or redirects to them → `blocked_address`; Hamlet can rename but not change address.

**Depends on**: Phase 2, US1; edit rules build on US3 (T068).

### Tests for User Story 5

- [X] T083 [P] [US5] Tests in `zerver/tests/test_incoming_feeds_fetch.py` with mocked DNS: loopback, `::1`, link-local/metadata, unspecified, multicast, `INCOMING_FEEDS_DENIED_NETWORKS` and Zulip service hosts blocked, including when any one of several resolved addresses is blocked, after a redirect, and under DNS rebinding (connection pinned to validated IP with SNI/Host preserved) (US5-4, FR-030); ordinary feeds still use the proxy
- [X] T084 [P] [US5] Tests in `zerver/tests/test_incoming_feeds.py`: setting off (default and when `CORPORATE_ENABLED`) → mark rejected on create/PATCH/preview (US5-2); admin can mark/unmark with `INCOMING_FEED_COMPANY_NETWORK_CHANGED` audit (US5-1, US5-5, FR-031); non-admin maintainer cannot change address/auth of a marked feed or set the mark, but can pause/rename/retopic/re-interval (US5-3); preview returns `company_network_option_available` only for admins with the setting on

### Implementation for User Story 5

- [X] T085 [US5] Implement the company-network adapter in `zerver/lib/incoming_feeds/fetch.py`: `proxies={}`, resolve-validate-pin per hop, built-in blocklist plus `settings.INCOMING_FEEDS_DENIED_NETWORKS` plus this server's addresses and `zulip.conf` service hosts, `BLOCKED_ADDRESS` status (research.md R4 item 4)
- [X] T086 [US5] Enforce data-model.md `IncomingFeed.is_company_network` rules in `zerver/lib/incoming_feeds/permissions.py` and `zerver/actions/incoming_feeds.py` (admin + server setting; FR-018 admin-only address/auth edits on marked feeds; audit `INCOMING_FEED_COMPANY_NETWORK_CHANGED`), and accept `is_company_network` in preview/create/PATCH in `zerver/views/incoming_feeds.py`
- [X] T087 [US5] Web: **This feed is on our company network** option in the add/edit modal when `server_incoming_feeds_company_network_enabled` and the user is an admin (shown after a refused preview), building icon in Feeds tab and org panel (`web/src/incoming_feeds_ui.ts`, `web/templates/incoming_feeds/`, `web/templates/stream_settings/stream_feeds.hbs`)
- [X] T088 [US5] Document `is_company_network` and `company_network_option_available` in `zerver/openapi/zulip.yaml`; operator docs for the setting and Smokescreen interaction in `docs/production/` (e.g. `docs/production/settings.md` / `securing-your-zulip-server.md`); company-network section in `starlight_help/src/content/docs/add-a-feed-to-a-channel.mdx`
- [X] T089 [US5] Visual verification with `/visual-test` of the company-network checkbox and building icon (light/dark, narrow/wide)

**Checkpoint**: Intranet feeds work on opted-in self-hosted servers only, with internal services unreachable.

---

## Phase 8: User Story 6 - Web-public feed links (Priority: P3)

**Goal**: Unsigned feed links for web-public channels/topics in organizations with spectator access, returning exactly what a spectator sees.

**Independent Test**: Quickstart Scenario 2 step 9: with spectator access on, the anonymous link for a web-public channel works with no params; making the channel private (or disabling spectator access) → 404 with no cached content served.

**Depends on**: US2.

- [X] T090 [P] [US6] Tests in `zerver/tests/test_feed_links.py`: anonymous channel and topic links return spectator-visible messages (US6-1); non-web-public channel, spectator access off, or narrows other than channel/topic → identical 404; after the channel stops being web-public a previously cached entry is not served (US6-2); `Cache-Control: public`; `POST /feed_links` returns `anonymous_url` only when eligible
- [X] T091 [US6] Implement anonymous serving in `zerver/lib/feed_links.py` and `zerver/views/feed_links.py`: require `realm.allow_web_public_streams_access()` and the channel currently `is_web_public` (not `is_web_public_narrow`), `fetch_messages(is_web_public_query=True, maybe_user_profile=None)`, separate `web_public` cache namespace re-checked per request; add `anonymous_url` to `POST /feed_links`
- [X] T092 [US6] Offer the anonymous link in the **Copy feed link** flow for web-public channels/topics (`web/src/feed_links.ts`); document `anonymous_url` in `zerver/openapi/zulip.yaml`; add a web-public section to `starlight_help/src/content/docs/feed-links.mdx`

**Checkpoint**: Web-public feeds are available anonymously and stop immediately when no longer public.

---

## Phase 9: User Story 7 - Export and import feeds as OPML (Priority: P3, GA)

**Goal**: Owners/admins export the organization's feeds to OPML 2.0 and import OPML from Zulip or any reader.

**Independent Test**: Quickstart Scenario 6: export as Iago (no secrets, redacted URLs), import into another realm with a fallback channel; feeds recreated, those needing secrets paused, first fetch posts only 3 items each.

**Depends on**: Phase 2, US1 (`do_create_incoming_feed`).

- [X] T093 [P] [US7] Tests in `zerver/tests/test_incoming_feeds_opml.py`: export content per contracts/opml.md with no secrets and redacted `xmlUrl` (US7-1); import from Zulip export and from a generic reader OPML with nested folders; channel match by name else fallback (US7-2); auth or `•••` entries created paused `needs_secret` (US7-3); never company-network and `posted_initial_items=False` (US7-4); duplicates skipped; entity/external-entity OPML rejected; 1 MB / 500-outline limits; non-admin rejected (US7-5)
- [X] T094 [US7] Implement `GET /incoming_feeds/opml` and `POST /incoming_feeds/opml` in `zerver/views/incoming_feeds.py` with export/import helpers in a new `zerver/lib/incoming_feeds/opml.py` (ElementTree build, `defusedxml` parse, per-entry results), reusing `do_create_incoming_feed` with data-model.md `IncomingFeed.is_company_network` forced False and `IncomingFeed.paused_reason` NEEDS_SECRET where required; routes in `zproject/urls.py`
- [X] T095 [US7] Document both OPML endpoints in `zerver/openapi/zulip.yaml` (+ changelog entry) and add **Export OPML** / **Import OPML** (with fallback channel picker and per-entry results) to `web/src/settings_incoming_feeds.ts` and `web/templates/settings/admin_incoming_feeds.hbs`
- [X] T096 [US7] Help center: export/import section in `starlight_help/src/content/docs/add-a-feed-to-a-channel.mdx`; visual verification of the import dialog with `/visual-test`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Lifecycle gating, data export, docs and final verification across stories

- [X] T097 [P] Point the RSS integration to Channel Feeds: update the `rss` entry in `zerver/lib/integrations.py` and help center cross-links (`starlight_help/src/content/docs/bots-overview.mdx`), including guidance for organizations with an active `zulip_rss` bot to replace it (FR-049); note a follow-up PR to `python-zulip-api` for `integrations/rss/doc.md`
- [X] T098 Gating hooks with tests in `zerver/tests/test_incoming_feeds.py`: pause a channel's feeds with `paused_reason=channel_archived` in `do_deactivate_stream` (`zerver/actions/streams.py`, no auto-resume on unarchive); pause a realm's feeds with `paused_reason=plan` in `do_change_realm_plan_type` (`zerver/actions/realm_settings.py`); all feed-in views reject and the UI hides the feature when `INCOMING_FEEDS_ENABLED=False` or the plan lacks it, retaining data (FR-048, Edge Cases; data-model.md `IncomingFeed.paused_reason`)
- [X] T099 Realm export/import of feeds in `zerver/lib/export.py` and `zerver/lib/import_realm.py` per data-model.md §9 (exclude data-model.md `IncomingFeed.encrypted_secret`, `IncomingFeed.secret_origin`, `IncomingFeed.etag`, `IncomingFeed.last_modified`; store redacted `IncomingFeed.url`; remap FKs incl. `IncomingFeedItem.message`; imported feeds needing secrets paused NEEDS_SECRET; `is_company_network=False`), with tests in `zerver/tests/test_import_export.py`
- [X] T100 [P] Optional item-history pruning in the worker (`zerver/worker/incoming_feeds.py`) per data-model.md §2 retention for `IncomingFeedItem` (not seen in last 30 fetches and older than 180 days), with a test; skip if maintainers prefer unbounded retention
- [X] T101 Prepare discussion notes for the PR description (pause-and-discuss items from plan.md Constitution Check G2, G3, G8, G10 and Risks): security review request (SSRF, secrets, unauthenticated endpoint), migrations, "Channel feeds" naming clash (research.md R1), hiding Feed Bot from bot admin UI
- [X] T102 Run full verification: `./tools/lint`, `./tools/test-backend --coverage` for `zerver.tests.test_incoming_feeds*`, `test_feed_links`, `test_events`, `test_audit_log`, `test_import_export`, `test_openapi`, `test_markdown`, `test_message_send`; `./tools/test-js-with-node`; `./tools/test-migrations`; `./tools/test-api`; then walk through every quickstart.md scenario
- [X] T103 Run the `/self-review` checklist over the whole branch and fix findings in the commits that introduced them (Commit Discipline)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS the feeds-in stories (US1, US3, US4, US5, US7)
- **US2 (Phase 4)**: Depends on Setup only; may run before or in parallel with Phase 2/US1
- **US1 (Phase 3)**: Depends on Phase 2
- **US3, US4 (Phases 5–6)**: Depend on US1; independent of each other
- **US5 (Phase 7)**: Depends on US1; PATCH rules build on US3 (T068)
- **US6 (Phase 8)**: Depends on US2 only
- **US7 (Phase 9)**: Depends on US1 (create action); GA milestone
- **Polish (Phase 10)**: T097/T101 any time; T098/T099 after US1 and US3; T102/T103 last

### User Story Dependencies

```text
Setup ──► Foundational ──► US1 ──┬──► US3 ──► US5
  │                              ├──► US4
  │                              └──► US7 (GA)
  └──► US2 ──► US6
```

### Within Each User Story

- Models/migrations before actions; actions before views; views before web UI
- Tests are written in the same commit as the code they cover; every commit passes lint and tests
- OpenAPI docs land with the endpoint they document
- Help center and visual verification close each user-facing story

### Parallel Opportunities

- Phase 1: T002–T006 in parallel
- Phase 2: T009, T012 parallel with the rest; T017, T018, T019 parallel once T013 exists
- Feeds in and feeds out tracks (US1 vs US2) can be developed by different people simultaneously
- Within US1: T023–T028 tests in parallel; T029, T030 and T040 in parallel
- Within US2: T047–T051 in parallel; T060 and T063 parallel with server work
- US3 and US4 in parallel after US1; US6 in parallel with any feeds-in story

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Parser tests in zerver/tests/test_incoming_feeds_parse.py"
Task: "Fetch tests in zerver/tests/test_incoming_feeds_fetch.py"
Task: "API/action tests in zerver/tests/test_incoming_feeds.py"

# Independent library modules together:
Task: "Implement zerver/lib/incoming_feeds/parse.py"
Task: "Implement zerver/lib/incoming_feeds/format.py"
Task: "Web state module web/src/incoming_feeds.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Signing tests in zerver/tests/test_feed_links.py"
Task: "Cache tests in zerver/tests/test_feed_links.py"   # same file: coordinate or split classes
Task: "Web web/src/feed_links.ts copy-link flow"
Task: "Node tests web/tests/feed_links.test.cjs"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (prep commits first: `silence_mentions`, Feed Bot)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart Scenario 1
5. Demo internally

Alternative MVP per plan.md phasing: US2 (feed links) first, since it
needs no schema beyond one column and no new processes. Either P1
story alone is a valid MVP; the beta needs both.

### Incremental Delivery

1. Setup + prep commits (each could be its own PR)
2. US2 → validate Scenario 2 → (feeds out usable)
3. Foundational + US1 → validate Scenario 1 → beta MVP of feeds in
4. US3 + US4 → maintenance and health (removes "bot stopped posting")
5. US5 → company-network feeds for self-hosted
6. US6 → anonymous web-public links
7. Polish gating + export → beta (2027-03-29)
8. US7 OPML → GA (2027-06-07)

### Parallel Team Strategy

1. Team completes Setup together
2. Developer A: Foundational → US1 → US3/US5; Developer B: US2 → US6; Developer C (after US1): US4 → US7
3. Stories integrate through events and shared `permissions.py` only

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- `NNNN` in migration names is the next free migration number at implementation time
- Commit messages via the `/commit-message` skill; moves/extractions in separate commits
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence

---

## Implementation Notes (recorded by `/speckit-implement`)

Decisions made during implementation (nobody was available to ask):

- **T001**: `python-dateutil` was not added. It has no type stubs in the
  locked environment and `uv.lock` can't be updated offline; feed dates
  are parsed with a small RFC 3339 parser plus
  `email.utils.parsedate_to_datetime` in `zerver/lib/incoming_feeds/parse.py`.
- **T010–T012**: Adding Feed Bot to `REALM_INTERNAL_BOTS` shifted user
  IDs and seat counts across ~200 existing tests and changed billing
  seat counts for every realm. Feed Bot is instead created lazily, per
  realm, by `get_or_create_feed_bot` when the organization's first feed
  is added (self-owned `DEFAULT_BOT`), and listed in
  `DISABLED_REALM_INTERNAL_BOTS` so its email is reserved. So there is no
  data migration (T011). `get_system_bot` ignores `realm_id`, so lookups
  use `get_feed_bot(realm)`. Tests: `test_feed_bot_creation_is_idempotent`,
  `test_feed_bot_is_a_bot`.
- Feed Bot's messages go through the normal send access checks
  (`skip_stream_access_check` is reserved for outgoing webhook bots). A
  feed in a channel where Feed Bot can't post (e.g. announcement-only
  channels limited to administrators) reports `cannot_post` and counts
  as a failure, which surfaces through health notices and the Feeds tab.
- **T013**: `IncomingFeed.failure_notice_message` and
  `IncomingFeedItem.message` (data-model.md) are stored as plain
  `failure_notice_message_id` / `message_id` integers rather than
  foreign keys, like `Stream.first_message_id`: as `SET_NULL` foreign
  keys they added two `UPDATE` queries to every message deletion
  (caught by the query-count tests in `test_message_delete` and
  `test_retention`). A deleted notice is simply not found when it would
  be edited.
- If `name` is omitted on create, the server fetches the feed and uses
  its title (falling back to the host name).
- When a fetch finds more than 10 new items, the 10 newest are posted
  oldest first, followed by an "…and N more" message.
- Editing a feed paused with `needs_secret` so that it no longer needs a
  secret resumes it automatically.
- Health notices put both the status line and the response excerpt in
  code blocks built with `wrap_in_code_block`.
- `incoming_feeds` in `POST /register` and `incoming_feed` events omit the
  per-user `can_maintain`; `GET /incoming_feeds` includes it.
- `POST /incoming_feeds/preview` treats an omitted `is_company_network`
  as the edited feed's current value (or `false` for new feeds).
- **T036**: no logrotate entry; the scheduler has no dedicated log file
  (its supervisor stdout log is rotated like the other `zulip-once`
  programs).
- **T095**: `GET /incoming_feeds/opml` returns an OPML file rather than
  JSON, which the OpenAPI tooling can't describe, so it is marked
  `intentionally_undocumented`; `POST /incoming_feeds/opml` is documented,
  with `fallback_channel_id` as a query parameter (the server also
  accepts it in the form body).
- **T099**: Realm exports include feeds and their seen-item hashes (as
  hex), so imported feeds don't repost old items. Exports never include
  the secret, its origin, `etag`/`last_modified` or the failure notice;
  addresses are redacted. Imported feeds needing a secret or full address
  are paused with `needs_secret`, and `is_company_network` is reset.
- **T100**: Item-history pruning was skipped: the model records
  `date_seen` only, not when an item was last seen, so the "not seen in
  the last 30 fetches" rule needs another column. Rows are small (32-byte
  hash); revisit if tables grow.

- **T061**: **Copy feed link** is in the channel, topic and Starred
  messages menus, and in a new RSS button in the message view header for
  DM, group DM, mentions, sender and followed views. Search views have no
  entry point yet: their header shows the search bar instead of the
  title area, and adding a button there is a design question (listed
  below).
- **T059**: the changelog file is `ZF-feed01.md` (tooling only merges
  `ZF-` plus six characters). Feed links' secret rotation on user
  deactivation and realm reactivation writes no audit log entry; only a
  user's own reset does.

- **T042**: the channel menu's **Channel feeds** item appears when feeds
  are available and the user can add feeds to the channel or the
  channel already has feeds (so maintainers can reach existing ones).
- **T043**: "Who can add feeds to channels" lives under Channel
  permissions and is always shown, even when feeds are disabled on the
  server, like other permission settings.
- **T041/T073**: after a preview, an untouched topic field is filled
  with the suggested topic; editing a feed whose address has hidden
  values requires the full address to be typed in again before
  previewing, since the stored address is never sent to clients.
- **T046/T065/T077/T089/T096**: visual verification ran with Puppeteer
  (light/dark, wide/480px). Fixed along the way: the company-network
  checkbox layout, mid-word breaks in the Feeds table, and the width of
  the feed link fallback modal's URL fields. At 480px the feeds tables
  scroll sideways like other settings tables. Long-string languages
  couldn't be checked since there are no translations yet.

- **T102**: The full checks pass: lint, mypy, the complete backend suite, node tests, `test-migrations` and `test-api`. Backend coverage is 100% for every new incoming-feeds and feed-links module. For `test-api`, the new endpoints get real example values from `zerver/openapi/curl_param_value_generators.py`, and the create/preview/update curl examples leave out the mutually exclusive auth parameters. The curl example generator in `zerver/openapi/markdown_extension.py` now sends a multipart endpoint's other parameters with `--form-string`, because curl rejects `--data-urlencode` combined with `-F`. The OPML example uploads `zerver/tests/fixtures/incoming_feeds/feeds.opml`. No work tree is left behind to walk the quickstart scenarios by hand, so each one is checked by the backend tests (`test_incoming_feeds*`, `test_feed_links`) plus the Puppeteer visual checks noted above.
- **T103**: Did a self-review of the whole diff. Checked for XSS: templates escape their output, the response excerpt goes in with `.text()`, and error messages go through `xhr_error_message`. Checked access control: the `can_add_incoming_feeds_group`/`can_maintain` checks, the Feed Bot send going through normal channel access checks, and the `/feed/` link signatures. Searches for debugging code, untranslated strings and stray `Any` came back clean. Commit-splitting guidance is not applicable, because this step leaves changes uncommitted.

### Discussion notes for the PR description (T101)

- **Security review requested**: SSRF surface of feed fetching (all
  ordinary fetches go through Smokescreen via `OutgoingSession`;
  company-network feeds bypass it with resolve-check-pin per redirect
  hop and an always-blocked list); credential storage (AES-256-GCM with
  `incoming_feeds_credentials_key`, associated data binding feed ID and
  origin, never returned by the API, never sent cross-origin on
  redirects); the unauthenticated `/feed/` endpoint for feed links
  (HMAC-signed, uniform 404s, rate-limited per IP).
- **Migrations**: `Realm.can_add_incoming_feeds_group` (nullable →
  backfill → non-null), `UserProfile.feed_link_secret` (nullable →
  batched backfill, `atomic=False` → non-null), and the two new tables.
- **Naming**: "Channel feeds" may be confused with feed links / "Copy
  feed link" (research.md R1); both menus currently use the RSS icon.
- **Icons**: **Copy feed link** and **Channel feeds** both use the RSS
  icon in the channel menu.
- **Feed links in search views**: where to put **Copy feed link** for
  search results (T061).
- **Feed Bot visibility**: Feed Bot is a normal bot owned by itself and
  appears in the bots list; hiding it from bot administration UI is
  left for discussion.
- **Operations**: new `incoming_feeds` queue worker and
  `zulip_schedule_incoming_feed_fetches` supervisor program.
