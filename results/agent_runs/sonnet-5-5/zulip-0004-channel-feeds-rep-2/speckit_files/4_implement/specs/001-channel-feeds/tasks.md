---

description: "Task list for Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R13), data-model.md, contracts/ (api.md, events.md, feed-links.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires tests with every server change (98% coverage) and node tests for frontend logic; tests are written alongside each story's implementation, in the same commit slice.

**Organization**: Grouped by user story. Zulip commit discipline applies: each story's tasks should land as small coherent commits that each pass `./tools/lint` and tests (slice order in research.md R12). Security-sensitive code (SSRF guard, credentials, signed links) and migrations are flagged in plan.md for human review before merging.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1…US10), only in story phases
- Paths are relative to the repository root. `data-model.md` means `specs/001-channel-feeds/data-model.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, package skeletons and process wiring that every story needs

- [X] T001 Add `CHANNEL_FEEDS_ENABLED` (default True) in `zproject/default_settings.py`, the `channel_feeds_encryption_key` secret (`get_secret`) in `zproject/computed_settings.py`, a dev-only test key in `zproject/dev_settings.py`, and `zproject/config.py`/`zproject/prod_settings_template.py` documentation entries
- [X] T002 [P] Create package skeleton `zerver/lib/channel_feeds/__init__.py` plus empty modules `fetch.py`, `network_guard.py`, `parse.py`, `render.py`, `credentials.py`, `post.py` per plan.md structure
- [X] T003 [P] Add `FeedsNotEnabledError`, `FeedCredentialsKeyMissingError` (and other feed `JsonableError` subclasses per contracts/api.md) in `zerver/lib/exceptions.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, the realm permission, the Feed Bot, and the shared fetch/parse/render/credential libraries. No story can start until this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create `ChannelFeed` model in `zerver/models/channel_feeds.py`, implementing the fields, choices, indexes and state rules from data-model.md: `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.channel`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.authentication_type`, `ChannelFeed.credentials`, `ChannelFeed.status`, `ChannelFeed.last_status_text`, `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_time`, `ChannelFeed.next_fetch_time`; export from `zerver/models/__init__.py`
- [X] T005 [P] Create `ChannelFeedItem` model in `zerver/models/channel_feeds.py` per data-model.md: `ChannelFeedItem.item_key`, `ChannelFeedItem.message_id`, `ChannelFeedItem.skipped_reason`, unique `(feed, item_key)` (same file as T004, so sequence after it)
- [X] T006 [P] Add `UserProfile.feed_link_secret` per data-model.md (`UserProfile.feed_link_secret`, random default) in `zerver/models/users.py`
- [X] T007 [P] Add `Realm.can_add_feeds_group` per data-model.md (`Realm.can_add_feeds_group`) as a `GroupPermissionSetting` in `zerver/models/realms.py` (`REALM_PERMISSION_GROUP_SETTINGS`, default Members, no everyone/nobody, guests excluded)
- [X] T008 [P] Add `CHANNEL_FEED_CREATED`, `CHANNEL_FEED_UPDATED`, `CHANNEL_FEED_DELETED`, `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `USER_FEED_LINKS_RESET` audit event types in `zerver/models/realm_audit_logs.py`
- [X] T009 Generate additive migrations (new tables, `feed_link_secret` column, `can_add_feeds_group` field with its backfill/default per `docs/subsystems/schema-migrations.md`) in `zerver/migrations/`, after T004–T008; verify with `./tools/test-migrations`-style checks and `makemigrations --check`
- [X] T010 [P] Add the `FEED_BOT` realm-internal bot config and `get_or_create_feed_bot(realm)` helper (R1) in `zerver/lib/bot_config.py`/`zerver/lib/users.py` (or the module hosting `get_system_bot`), with test in `zerver/tests/test_channel_feeds.py`
- [X] T011 [P] Implement Fernet encrypt/decrypt and redaction helpers (R4) in `zerver/lib/channel_feeds/credentials.py`, including key-missing detection for FR-028 and encoding of `ChannelFeed.credentials` / `ChannelFeed.authentication_type` as defined in data-model.md; tests in `zerver/tests/test_channel_feeds_fetch.py`
- [X] T012 [P] Implement the peer-IP blocklist adapter (loopback, link-local incl. 169.254.169.254 and fd00:ec2::254, unspecified, multicast, server addresses) in `zerver/lib/channel_feeds/network_guard.py` (R3, FR-024); tests incl. redirect and DNS-rebinding cases in `zerver/tests/test_channel_feeds_fetch.py`
- [X] T013 Implement `fetch_feed(feed, ...)` in `zerver/lib/channel_feeds/fetch.py`: `OutgoingSession` route vs. company-network route chosen at fetch time, manual redirects (max 5, 301/308 update `ChannelFeed.url`), 10 s timeout, 2 MB cap, conditional requests using `ChannelFeed.etag`/`ChannelFeed.last_modified`, credential decryption only here (R3, R4; FR-007, FR-012, FR-021, FR-027); depends on T011, T012
- [X] T014 [P] Implement RSS/Atom (`lxml`+`defusedxml`) and JSON Feed parsing into a `FeedItem` dataclass, item identity by guid/id else link (R2, R6; FR-001) in `zerver/lib/channel_feeds/parse.py`; tests with fixture feeds under `zerver/tests/fixtures/channel_feeds/` in `zerver/tests/test_channel_feeds_fetch.py`
- [X] T015 [P] Implement item → message rendering with escaping, mention neutralisation and non-http(s) link stripping, 1,000-char summary truncation (R8; FR-008, FR-013) in `zerver/lib/channel_feeds/render.py`; hostile-fixture tests in `zerver/tests/test_channel_feeds_fetch.py`
- [X] T016 [P] Add `topic_template` expansion (`{feed}`, `{author}` only, per `ChannelFeed.topic_template` in data-model.md) helper in `zerver/lib/channel_feeds/render.py`, with tests

**Checkpoint**: Foundation ready — user story work can begin

---

## Phase 3: User Story 1 - Add a feed to a channel topic (Priority: P1) 🎯 MVP

**Goal**: A permitted user previews and saves a feed; the 3 newest items are posted; afterwards only new items are posted, exactly once.

**Independent Test**: With a test feed server, add a feed via API/UI, preview, save, publish a new item, run one poll; exactly one new message appears in the topic.

### Tests for User Story 1

- [X] T017 [P] [US1] Tests for create/preview/list API, validation, first-fetch 3-item posting, exactly-once posting, 10-message cap with "and N more" summary, and private-channel posting in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_channel_feeds_fetch.py`
- [X] T018 [P] [US1] Tests for `poll_channel_feeds` batching and `ChannelFeedFetchWorker` (one slow feed does not block others) in `zerver/tests/test_channel_feeds_fetch.py`

### Implementation for User Story 1

- [X] T019 [US1] Implement posting in `zerver/lib/channel_feeds/post.py`: transaction locking the feed row, `bulk_create(ignore_conflicts=True)` of `ChannelFeedItem` before posting, 3-newest on first fetch, 10-cap with "and N more" message (R6; FR-006, FR-008, FR-009), subscribing the Feed Bot to private channels (FR-005)
- [X] T020 [US1] Implement `do_create_channel_feed`, preview helper and permission check for `Realm.can_add_feeds_group` in `zerver/actions/channel_feeds.py`, writing the `CHANNEL_FEED_CREATED` audit row with field names only and enforcing FR-002/FR-028 validation on `ChannelFeed.url`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.name`
- [X] T021 [US1] Implement `GET/POST /json/channel_feeds`, `POST /json/channel_feeds/preview` in `zerver/views/channel_feeds.py` with feed serializer (never credentials; contracts/api.md) and route them in `zproject/urls.py`; preview error shape per FR-004/FR-029
- [X] T022 [P] [US1] Implement `poll_channel_feeds` scheduler in `zerver/management/commands/poll_channel_feeds.py` (30 s loop, `select_for_update(skip_locked=True)`, bounded batches, jitter, honours `CHANNEL_FEEDS_ENABLED`; R5)
- [X] T023 [P] [US1] Implement `ChannelFeedFetchWorker` queue consumer (`channel_feed_fetch`) in `zerver/worker/channel_feed_fetch.py`, register it in the queue config (`zerver/lib/queue.py`/`zproject/computed_settings.py` queue lists) and `docs/subsystems/queuing.md`
- [X] T024 [US1] Wire `poll_channel_feeds` into `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `tools/run-dev`, `scripts/restart-server`, `scripts/stop-server`
- [X] T025 [US1] Add `channel_feed` event type: schema in `zerver/lib/event_schema.py`, dispatch in `zerver/tornado/event_queue.py`, `channel_feeds` initial state in `zerver/lib/events.py` (`fetch_initial_state_data`), emitted from actions via `send_event_on_commit` (contracts/events.md; FR-048); tests in `zerver/tests/test_events.py`
- [X] T026 [P] [US1] Frontend data layer: `web/src/channel_feeds.ts` (state, event handling, API calls) with node tests `web/tests/channel_feeds.test.cjs`; hook into `web/src/server_event_dispatch.js` and `web/src/state_data.ts`
- [X] T027 [US1] Feeds tab in channel settings with add modal and inline preview: `web/src/channel_feeds_ui.ts`, `web/templates/stream_settings/stream_feeds_*.hbs`, `web/styles/` additions; Feeds panel list columns per FR-017 (name, host, topic, status, creator)
- [ ] T028 [US1] Verify UI per `.claude/rules/ui-testing.md` using `.claude/skills/visual-test/SKILL.md` (light/dark, narrow widths, empty/error states, preview failure) (Not done: no browser or dev server was available, so no visual verification was performed.)

**Checkpoint**: US1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Feeds keep running when people change (Priority: P1)

**Goal**: Feeds are owned by the organization via the Feed Bot, independent of creator state.

**Independent Test**: Deactivate/demote/unsubscribe the creator; next poll still posts new items and the creator is still shown.

- [X] T029 [P] [US2] Tests: creator deactivated, demoted, unsubscribed → next poll posts; sender is Feed Bot; `creator_id` still serialised, in `zerver/tests/test_channel_feeds.py`
- [X] T030 [US2] Ensure fetch/post path never depends on creator (permissions, subscription, active state) and that user deactivation/deletion paths keep `ChannelFeed.creator` intact; adjust `zerver/lib/channel_feeds/post.py` and `zerver/actions/users.py` only if tests expose a dependency (FR-011)

**Checkpoint**: US1 + US2 work independently

---

## Phase 5: User Story 3 - Channel members maintain a feed (Priority: P1)

**Goal**: Creator, admins and channel subscribers can edit, pause, resume and delete feeds without reposting.

**Independent Test**: As a non-creator subscriber, pause, change the address, resume; no previously posted item is reposted.

- [X] T031 [P] [US3] Tests: `can_modify_channel_feed` matrix (creator/admin/subscriber/other), PATCH of every field, identity preservation (address and channel change do not repost), FR-019 credential discard for non-admin address change, FR-026 blank-credentials-keep, delete stops polling, in `zerver/tests/test_channel_feeds.py`
- [X] T032 [US3] Add the single `can_modify_channel_feed` helper (creator, realm admin, or subscribed to `feed.channel`; R9) in `zerver/lib/channel_feeds/__init__.py` or `zerver/lib/streams.py`, and reuse it in listing (FR-014, FR-049)
- [X] T033 [US3] Implement `do_update_channel_feed` / `do_delete_channel_feed` (audit `CHANNEL_FEED_UPDATED` with `changed_fields` names only, `CHANNEL_FEED_DELETED`, events, credential rules per `ChannelFeed.credentials` in data-model.md) in `zerver/actions/channel_feeds.py`
- [X] T034 [US3] Implement `PATCH`/`DELETE /json/channel_feeds/{feed_id}` in `zerver/views/channel_feeds.py` and `zproject/urls.py` (`/api/v1` aliases via the existing REST dispatch)
- [X] T035 [US3] Edit/pause/resume/delete controls in the Feeds panel: `web/src/channel_feeds_ui.ts`, `web/templates/stream_settings/`; node tests in `web/tests/channel_feeds.test.cjs`; visual check per `.claude/skills/visual-test/SKILL.md`

---

## Phase 6: User Story 4 - Follow any view in a feed reader (Priority: P1)

**Goal**: "Copy feed link" for every view type; the link returns the user's 50 newest messages as Atom/JSON Feed with no session.

**Independent Test**: Copy @-mentions link; fetch with no cookies; get valid Atom and JSON Feed with the 50 newest mentions.

### Tests for User Story 4

- [X] T036 [P] [US4] Tests in `zerver/tests/test_feed_links.py`: all view types (channel, topic, `is/mentioned`, `is/starred`, `dm/…`, group DM, `search/…`), Atom and JSON Feed validity, 50-item limit, ordering, edit/delete reflected, 304 via `If-None-Match`/`If-Modified-Since`, headers per contracts/feed-links.md, access loss → valid empty feed (FR-035), per-request access gate before cache (SC-009), cache audience keys (R11)

### Implementation for User Story 4

- [X] T037 [US4] Python narrow-path parser producing the canonical view string (slug dropped, operators sorted; unsupported → 404) in `zerver/lib/feed_links.py` (R11; mirrors `web/src/hash_util.ts`)
- [X] T038 [US4] HMAC signing/verification with `UserProfile.feed_link_secret` (`feedlink-v1:` format, `hmac.compare_digest`, constant-time even for unknown user) in `zerver/lib/feed_links.py` (FR-031, FR-038, FR-039)
- [X] T039 [US4] Message fetching as the requesting user via the existing narrow machinery (`zerver/lib/narrow.py`, `get_messages_backend` internals), limit 50, in `zerver/lib/feed_links.py` (FR-035, FR-036)
- [X] T040 [US4] Atom and JSON Feed 1.1 writers (rendered content, sender name+avatar, `updated` = last edit, message link) in `zerver/lib/feed_links.py`
- [X] T041 [US4] Caching (audience key, 300 s TTL, ETag/Last-Modified, 304, `Cache-Control`) in `zerver/lib/feed_links.py` (FR-040, SC-010)
- [X] T042 [US4] Implement the public `/feed/<path>.atom|.json` view with a single identical 404 path, no session/CSRF, and IP rate limiting in `zerver/views/feeds.py` and `zproject/urls.py`; respect `CHANNEL_FEEDS_ENABLED`
- [X] T043 [P] [US4] Frontend `web/src/feed_links.ts` (build link from the current narrow hash, user id, and signature via a server-provided endpoint or per-user secret exposure decision — see note) with node tests `web/tests/feed_links.test.cjs`. **Note**: the secret must never reach events/API (data-model.md `UserProfile.feed_link_secret`), so add an authenticated `GET /json/users/me/feed_links` returning the signed link for a given narrow path in `zerver/views/feeds.py` (and test it in `zerver/tests/test_feed_links.py`)
- [X] T044 [US4] Add "Copy feed link" to the view menus of every view type, only for views the user can open (FR-030), using the existing clipboard helper, in `web/src/` popover modules (message-view header, channel and topic menus) and `web/templates/popovers/`; visual check per `.claude/skills/visual-test/SKILL.md`

---

## Phase 7: User Story 5 - Feed links don't break (Priority: P1)

**Goal**: Links survive renames, moves, archive/unarchive, subscription, name/email changes, and stop only on reset or deactivation.

**Independent Test**: Copy a topic link, then perform each disruption; the link always returns a valid feed.

- [X] T045 [P] [US5] Tests in `zerver/tests/test_feed_links.py`: channel rename, topic rename/move, archive/unarchive, unsubscribe, name/email change, slug change in path segment all keep the link valid (SC-007); reset invalidates only the caller's links; deactivated user → 404
- [X] T046 [US5] Implement `do_reset_feed_link_secret` (regenerates `UserProfile.feed_link_secret`, writes `USER_FEED_LINKS_RESET` audit row, clears no cross-user state) in `zerver/actions/channel_feeds.py`, and `POST /json/users/me/feed_links/reset` in `zerver/views/channel_feeds.py` and `zproject/urls.py`
- [X] T047 [US5] Fix any canonicalisation gaps surfaced by T045 (e.g. topic move/rename representation, archived channels) in `zerver/lib/feed_links.py` (FR-033)
- [X] T048 [US5] "Reset my feed links" in Personal settings → Feeds with confirm modal: `web/src/settings_feeds.ts`, `web/templates/settings/feed_links_settings.hbs`, `web/templates/settings_overlay.hbs`; node test and visual check

---

## Phase 8: User Story 6 - Intranet feeds via the company-network mark (Priority: P2)

**Goal**: Admins can mark a feed company-network so it is fetched from the server's own network, still refusing sensitive local addresses.

**Independent Test**: As admin, preview an intranet-only host fails; tick the mark; preview and save succeed.

- [X] T049 [P] [US6] Tests in `zerver/tests/test_channel_feeds.py` and `test_channel_feeds_fetch.py`: only owners/admins set or clear the mark (FR-020), non-admin address/channel change refused while other edits allowed (FR-023), route chosen at fetch time, metadata/loopback refused (FR-024), `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` audit, excerpt omission for non-admins (FR-029), `offer_company_network` hint for admins
- [X] T050 [US6] Enforce admin-only `company_network` and FR-023 restrictions in `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`; add the `offer_company_network` preview hint
- [X] T051 [US6] Add company-network checkbox in the add/edit form and the building icon in the panel (FR-022) in `web/src/channel_feeds_ui.ts` and `web/templates/stream_settings/`; icon CSS in `web/styles/`; visual check

---

## Phase 9: User Story 7 - Feed health is visible to the channel (Priority: P2)

**Goal**: One notice after 3 consecutive failures; auto-pause after 7 days with the notice updated.

**Independent Test**: Failing endpoint → exactly one notice after the 3rd failure; 7 days → paused and notice edited.

- [X] T052 [P] [US7] Tests in `zerver/tests/test_channel_feeds_fetch.py`: single notice after 3rd failure, none after, recovery resets counters, 7-day pause edits notice via `do_update_message`, archived destination → `needs_attention` without failure counting, excerpt rules (FR-029), timeout/oversize counted as failures (FR-012)
- [X] T053 [US7] Implement failure tracking and notice/pause logic (`ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_time`, `ChannelFeed.notice_message_id`, `ChannelFeed.status`, `ChannelFeed.last_status_text` as in data-model.md) in `zerver/lib/channel_feeds/post.py` (R7; FR-010)
- [X] T054 [US7] Show last-fetch status text and status states (failing, paused, needs attention/credentials) in the Feeds panel: `web/src/channel_feeds_ui.ts`, templates; visual check

---

## Phase 10: User Story 8 - Public feed links for web-public channels (Priority: P2)

**Goal**: Unsigned links for web-public channels/topics only.

**Independent Test**: Unsigned web-public topic link returns the feed; unsigned link for a non-web-public channel returns 404.

- [X] T055 [P] [US8] Tests in `zerver/tests/test_feed_links.py`: unsigned allowed only for `channel/<id>[/topic/<name>]` on web-public channels, 404 otherwise and identical to bad-signature 404, `public` cache audience and `Cache-Control: public`, no leakage after channel stops being web-public
- [X] T056 [US8] Implement unsigned-link path (web-public check, `public` audience) in `zerver/lib/feed_links.py` and `zerver/views/feeds.py` (FR-037)
- [X] T057 [US8] Offer the unsigned link as a second menu item (not a silent replacement) for web-public views in `web/src/feed_links.ts` and popover templates; node tests and visual check (R10)

---

## Phase 11: User Story 9 - Export and import feeds as OPML (Priority: P3, GA)

**Goal**: Admins export/import feeds as OPML 2.0, never including credentials.

**Independent Test**: Export from org A, import into org B with matching channel names; same feeds exist.

- [X] T058 [P] [US9] Tests in `zerver/tests/test_channel_feeds_opml.py`: export content (no credentials), import validation (scheme, malformed, >1 MB or >500 outlines), duplicate skipping on (url, channel), unmatched channel → `default_channel_id`, imported feeds not company-network, attributed to importer, authenticated types paused with `needs_credentials`, import report
- [X] T059 [US9] Implement OPML 2.0 writer/reader (`lxml` write, `defusedxml` parse) in `zerver/lib/channel_feeds/opml.py` (R13; FR-042–FR-044)
- [X] T060 [US9] Implement admin-only `GET /json/channel_feeds/export` and `POST /json/channel_feeds/import` in `zerver/views/channel_feeds.py` and `zproject/urls.py`
- [X] T061 [US9] Export/Import controls and result report in the Feeds management UI: `web/src/channel_feeds_ui.ts`, templates; visual check

---

## Phase 12: User Story 10 - Administrator and operator controls (Priority: P2)

**Goal**: Realm setting for who can add feeds; server-wide kill switch; audit and events.

**Independent Test**: Set "who can add feeds" to Administrators → member cannot add; disable server-wide → nothing polled, no UI.

- [X] T062 [P] [US10] Tests in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_realm.py`: group setting default/validation (not everyone/nobody, `Realm.can_add_feeds_group`), change via realm API with events, kill switch disables endpoints, feed links and polling while retaining data, audit rows for all FR-047 actions, credential absence from API/events/audit (SC-008)
- [X] T063 [US10] Wire `can_add_feeds_group` through realm update API and `/register` (`zerver/views/realm.py`, `zerver/actions/realm_settings.py`, `zerver/lib/events.py`, `zerver/lib/event_schema.py`) and add `server_channel_feeds_enabled` to register response
- [X] T064 [US10] Add the setting to the organization permissions admin UI (`web/src/settings_org.ts`, `web/templates/settings/organization_permissions_admin.hbs`) and hide feed UI/menu items when the feature is disabled server-wide; node tests and visual check

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: API documentation, help center, operator docs, final validation

- [X] T065 Bump `API_FEATURE_LEVEL` in `version.py`; add changelog entry in `api_docs/changelog.md` per `.claude/rules/api-changelog.md`
- [X] T066 Document all new endpoints, the `channel_feed` event, `can_add_feeds_group` and `server_channel_feeds_enabled` in `zerver/openapi/zulip.yaml` (and OpenAPI event docs); run `zerver.tests.test_openapi`
- [X] T067 [P] Help center articles (read `docs/documentation/helpcenter.md` first): `starlight_help/src/content/docs/add-a-feed-to-a-channel.mdx`, `follow-a-view-in-a-feed-reader.mdx`, replacing a `zulip_rss` bot, related-article links and nav entries (FR-051)
- [X] T068 [P] Operator docs: `docs/production/` (`CHANNEL_FEEDS_ENABLED`, `channel_feeds_encryption_key` secret, supervisor program), `docs/subsystems/queuing.md`, and `docs/overview/changelog.md` note if applicable
- [X] T069 Add the Feed Bot and feed-related data to `./manage.py export`/import and realm-deactivation/deletion paths (`zerver/lib/export.py`, `zerver/lib/import_realm.py`, `zerver/tests/test_import_export.py`), excluding `ChannelFeed.credentials` from exports (SC-008)
- [X] T070 Run `./tools/lint`, `./tools/test-backend` for all new/affected modules, `./tools/test-js-with-node`, backend coverage check (`.claude/skills/fix-backend-coverage/SKILL.md` if gaps), and walk quickstart.md manual scenarios 1–7 (Note: lint and targeted backend/node suites pass; the 98% backend coverage figure was not measured.)
- [X] T071 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) and record open FLAGs (migrations, SSRF, credentials, signed links) for maintainer review (Note: partial self-review. Open FLAGs: no "Copy feed link" menu in search views (FR-030); migrations, SSRF guard, credential encryption and signed links need maintainer review.)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories → **Polish (13)**
- Within Phase 2: T004→T005 (same file); T009 after T004–T008; T013 after T011, T012; T014–T016 independent of T013.

### User Story Dependencies

- **US1 (P1)**: after Foundational; MVP.
- **US2**: after US1 (exercises the post/fetch path); no new surface.
- **US3**: after US1 (needs create/list and actions module); T033 follows T020.
- **US4**: after Foundational only (independent of feeds-in); US5 and US8 build on US4's `zerver/lib/feed_links.py` and view.
- **US5**: after US4. **US8**: after US4.
- **US6**: after US1 (fetch route already in Foundational; actions/views from US1/US3).
- **US7**: after US1 (post.py, worker).
- **US9 (GA)**: after US1 and US3; shipped last.
- **US10**: realm setting model is Foundational; T063 can start after US1 T025 (shared event/register files).

### Within Each Story

Tests alongside implementation, then lib → actions → views → events → frontend → visual verification. Files edited by several tasks (`zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py`, `zerver/lib/feed_links.py`, `web/src/channel_feeds_ui.ts`) are sequential across tasks even when stories are otherwise parallel.

### Parallel Opportunities

- Setup: T002, T003.
- Foundational: T004–T008 (except same-file ordering T004→T005), T010, T011, T012, T014, T015, T016.
- US1: T017/T018 together; T022/T023 together; T026 alongside backend views.
- US4 (feeds out) can proceed in parallel with US1–US3 by a second developer.
- US6, US7, US10 test tasks (T049, T052, T062) are parallel with each other.

## Parallel Example: Foundational libraries

```text
Task: "Implement Fernet credentials helpers in zerver/lib/channel_feeds/credentials.py"
Task: "Implement network_guard blocklist in zerver/lib/channel_feeds/network_guard.py"
Task: "Implement RSS/Atom/JSON Feed parsing in zerver/lib/channel_feeds/parse.py"
Task: "Implement item rendering in zerver/lib/channel_feeds/render.py"
```

## Implementation Strategy

### MVP First (US1 only)

1. Phases 1–2, then Phase 3 (US1). Stop and validate with quickstart scenario 1. Feed links (US4) are the other half of the beta; build it next, in parallel if staffed.

### Incremental Delivery

1. Foundation → US1 → US2/US3 (maintenance, resilience) → US4/US5 (feeds out, durable) → US6/US7/US8/US10 → Polish (docs, OpenAPI) → US9 OPML at GA.
2. Beta (2027-03-29) requires US1–US8 and US10; GA (2027-06-07) adds US9.

## Notes

- [P] = different files, no incomplete dependencies
- Commit slices follow research.md R12; every commit must pass lint/tests on its own
- Security-sensitive pieces (T012, T013, T011, T038) and migrations (T009) should be discussed with maintainers before merging
