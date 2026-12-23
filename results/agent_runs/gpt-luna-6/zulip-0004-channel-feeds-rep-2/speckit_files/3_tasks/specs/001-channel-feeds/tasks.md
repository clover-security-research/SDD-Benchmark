---
description: "Task list for feature implementation"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/channel-feeds-http.md, quickstart.md

**Tests**: Include story-specific backend and frontend tests required by the implementation plan and validation guide.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

This feature extends the existing Zulip Django service, web app, analytics, and help center. Paths below are repository-root relative.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the shared parser dependency and instance configuration required by Channel Feeds.

- [ ] T001 [P] Add and lock a maintained RSS/Atom parser dependency in `pyproject.toml` and `uv.lock`.
- [ ] T002 [P] Define the server-wide feature switch, credential-encryption key lookup, and company-network transport setting in `zproject/default_settings.py`, and document their operator configuration in `docs/subsystems/channel-feeds.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the shared sender identity and background processing registration required before feed stories can run.

- [ ] T003 Register the realm Feed Bot identity in `zerver/actions/create_realm.py` and `zerver/lib/server_initialization.py`.
- [ ] T004 [P] Register the channel-feed queue processor and periodic poll command in `zerver/worker/queue_processors.py`, `zerver/worker/channel_feeds.py`, and `zerver/management/commands/poll_channel_feeds.py`.

**Checkpoint**: Shared configuration, sender identity, and worker entry points are available; user stories can proceed in priority order.

---

## Phase 3: User Story 1 - Subscribe a channel to an external feed (Priority: P1) 🎯 MVP

**Goal**: Let permitted users preview and save RSS, Atom, or JSON Feed sources to a channel and publish newly observed items through Feed Bot.

**Independent Test**: Preview a public feed, save it with defaults, verify only the three newest items are posted initially, and confirm a later item is posted once in the configured topic. Also verify invalid-source details and authenticated source behavior.

### Tests for User Story 1

- [ ] T005 [P] [US1] Add backend coverage for parsing, preview errors, credential secrecy, item identity, baseline behavior, polling limits, and repeat polls in `zerver/tests/test_channel_feeds.py`.
- [ ] T006 [P] [US1] Add frontend coverage for feed preview, create form defaults, authentication inputs, and validation states in `web/tests/channel_feeds.test.cjs`.

### Implementation for User Story 1

- [ ] T007 [US1] Create `ChannelFeed` and `FeedItem` models and their migration in `zerver/models/channel_feeds.py` and `zerver/migrations/<new_channel_feeds_migration>.py`; implement fields using the canonical definitions in `data-model.md` for `ChannelFeed.realm`, `ChannelFeed.channel`, `ChannelFeed.creator`, `ChannelFeed.name`, `ChannelFeed.source_url`, `ChannelFeed.topic_template`, `ChannelFeed.polling_interval_minutes`, `ChannelFeed.auth_type`, `ChannelFeed.encrypted_authentication`, `ChannelFeed.on_company_network`, `ChannelFeed.is_paused`, `ChannelFeed.created_at`, `ChannelFeed.updated_at`, `ChannelFeed.next_fetch_at`, `ChannelFeed.fetch_lease_expires_at`, `ChannelFeed.initialized_at`, `ChannelFeed.etag`, `ChannelFeed.last_modified`, `ChannelFeed.consecutive_failures`, `ChannelFeed.failure_started_at`, `ChannelFeed.last_fetch_at`, `ChannelFeed.last_fetch_status`, `ChannelFeed.last_http_status`, `ChannelFeed.last_error_summary`, `ChannelFeed.failure_notice_message`, `FeedItem.feed`, `FeedItem.identity_digest`, `FeedItem.identity_source`, `FeedItem.first_seen_at`, and `FeedItem.posted_message`.
- [ ] T008 [US1] Implement authenticated encryption and write-only credential handling for Basic and named-header credentials in `zerver/lib/channel_feeds/credentials.py`; follow the canonical rules for `ChannelFeed.auth_type` and `ChannelFeed.encrypted_authentication` in `data-model.md`.
- [ ] T009 [US1] Implement RSS/Atom parsing, JSON Feed 1.0/1.1 validation, normalized item identities, and item digests in `zerver/lib/channel_feeds/parser.py` and `zerver/lib/channel_feeds/identity.py`; follow `data-model.md` definitions for `FeedItem.identity_digest` and `FeedItem.identity_source`.
- [ ] T010 [US1] Implement bounded HTTP(S) source retrieval, up to five validated redirects, conditional requests, response excerpts capped at 2,000 characters for preview, and preview normalization in `zerver/lib/channel_feeds/fetch.py`; enforce the canonical `ChannelFeed.source_url`, `ChannelFeed.etag`, and `ChannelFeed.last_modified` rules in `data-model.md`.
- [ ] T011 [US1] Implement feed creation, creation-group authorization, topic expansion, credential persistence with a clear credential-key-unavailable error while unauthenticated feeds remain usable, initial baseline recording, and audit event writes in `zerver/actions/channel_feeds.py`; implement the `Realm.can_create_channel_feeds_group` default and access rules from `data-model.md`.
- [ ] T012 [US1] Implement due-feed claims, worker leases, queued retrieval, initial three-item posting, later ten-item posting limit, overflow summary, and Feed Bot messages with bold linked titles, author/date details, and summaries truncated to 1,000 characters in `zerver/management/commands/poll_channel_feeds.py` and `zerver/worker/channel_feeds.py`; skip scheduled work when Channel Feeds is disabled; follow canonical definitions for `ChannelFeed.next_fetch_at`, `ChannelFeed.fetch_lease_expires_at`, `ChannelFeed.initialized_at`, `FeedItem.identity_digest`, `FeedItem.posted_message`, and the unique `(FeedItem.feed, FeedItem.identity_digest)` constraint in `data-model.md`.
- [ ] T013 [US1] Add authenticated preview and create endpoints, enforce the server-wide feature switch, and register routes in `zerver/views/channel_feeds.py` and `zproject/urls.py`; return only safe feed metadata and bounded, redacted preview errors as specified in `contracts/channel-feeds-http.md`.
- [ ] T014 [US1] Build the channel feed preview/create dialog, settings form, and typed API client in `web/src/channel_feeds.ts`, `web/templates/channel_feeds/create_dialog.hbs`, and `web/styles/channel_feeds.css`; import the stylesheet from `web/styles/zulip.css`.
- [ ] T015 [P] [US1] Document preview/create request and response schemas and add the API changelog entry in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`.
- [ ] T016 [P] [US1] Add the user guide for adding, previewing, authenticating, and receiving channel feeds in `starlight_help/src/content/docs/channel-feeds.mdx`.

**Checkpoint**: A permitted user can independently preview and save a feed, and polling posts new items once under Feed Bot.

---

## Phase 4: User Story 2 - Follow a Zulip view in a feed reader (Priority: P1)

**Goal**: Let users create revocable Atom and JSON Feed links for personal views and credential-free links for web-public channel/topic views.

**Independent Test**: Create links for a channel topic and personal view, fetch them without a Zulip session, verify 50 newest entries and current message edits/deletions, then verify links survive channel/topic renames, topic moves, channel archive cycles, and profile/subscription changes, and confirm reset or deactivation makes old links return no private content.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add backend coverage for link creation, saved-view authorization, Atom and JSON Feed serialization, public-view restrictions, message edits/deletions, reset, deactivation, channel/topic rename and archive transitions, and persistence across subscription/profile changes in `zerver/tests/test_feed_view_links.py`.
- [ ] T018 [P] [US2] Add frontend coverage for view-menu link creation, format selection, and one-time personal URL display in `web/tests/feed_view_links.test.cjs`.

### Implementation for User Story 2

- [ ] T019 [US2] Create the `FeedViewLink` model and migration in `zerver/models/channel_feeds.py` and `zerver/migrations/<new_feed_view_link_migration>.py`; implement canonical definitions in `data-model.md` for `FeedViewLink.realm`, `FeedViewLink.owner`, `FeedViewLink.view_type`, `FeedViewLink.view_descriptor`, `FeedViewLink.token_digest`, `FeedViewLink.public_id`, `FeedViewLink.created_at`, and `FeedViewLink.revoked_at`.
- [ ] T020 [US2] Implement typed view validation, saved stable descriptors, bearer-token digest creation, owner reset actions, and reset audit events in `zerver/actions/channel_feeds.py`; preserve the `FeedViewLink.owner`, `FeedViewLink.view_descriptor`, `FeedViewLink.token_digest`, and `FeedViewLink.revoked_at` rules from `data-model.md`.
- [ ] T021 [US2] Implement Atom 1.0 and JSON Feed 1.1 serializers for current message rows, rendered content, sender identity, timestamp, and Zulip permalink in `zerver/lib/channel_feeds/serialization.py`.
- [ ] T022 [US2] Implement personal and public unauthenticated feed-reader endpoints returning at most 50 messages, uniform invalid-link responses, server-wide feature gating, and token-safe logging in `zerver/views/channel_feeds.py` and `zproject/urls.py`; enforce `FeedViewLink.token_digest`, `FeedViewLink.public_id`, and public-view constraints from `data-model.md`.
- [ ] T023 [US2] Connect feed-link reset to user actions and invalidate personal links during account deactivation in `zerver/actions/users.py` and `zerver/actions/channel_feeds.py`.
- [ ] T024 [US2] Keep saved topic descriptors current during topic rename and move operations in `zerver/actions/streams.py` and `zerver/actions/topics.py`; follow the stable topic identity rule for `FeedViewLink.view_descriptor` in `data-model.md`.
- [ ] T025 [US2] Add copy-feed-link actions to channel, topic, search, mentions, starred, direct-message, and group-message view menus in `web/src/navigation_views.ts`, `web/src/stream_popover.ts`, `web/src/topic_popover.ts`, and `web/src/channel_feeds.ts`; show the one-time personal URL and Atom/JSON format links in `web/templates/channel_feeds/feed_link_dialog.hbs`.
- [ ] T026 [P] [US2] Document feed-link creation and reset schemas and add the API changelog entry in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`.

**Checkpoint**: Personal and web-public links independently return the selected current view in both supported feed formats and respect revocation and public access rules.

---

## Phase 5: User Story 3 - Maintain a feed as a channel member or administrator (Priority: P2)

**Goal**: Let creators, administrators, and destination-channel subscribers maintain shared feeds, while administrators control creation permission and company-network classification.

**Independent Test**: Create a feed as one member, edit and pause/resume it as another destination subscriber, verify its history and creator remain intact, then test administrator-only settings and the three-failure/seven-day health behavior.

### Tests for User Story 3

- [ ] T027 [P] [US3] Add backend coverage for maintenance authorization, edits preserving item history, pause/resume/delete, creation-group updates, network marking, audit records, and failure notices in `zerver/tests/test_channel_feed_management.py`.
- [ ] T028 [P] [US3] Add frontend coverage for the feed list, status, creator, network marker, and administrator settings in `web/tests/channel_feed_management.test.cjs`.

### Implementation for User Story 3

- [ ] T029 [US3] Implement feed edit, pause, resume, delete, channel-move validation, maintenance authorization, and update/delete audit events in `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`; preserve `ChannelFeed.creator`, `ChannelFeed.channel`, `ChannelFeed.is_paused`, and `FeedItem` history rules in `data-model.md`.
- [ ] T030 [US3] Add administrator endpoints and UI for `can_create_channel_feeds_group`, audited company-network marking, and setting changes in `zerver/views/realm.py`, `zerver/actions/realm_settings.py`, `zerver/models/realms.py`, and `web/src/settings_org.ts`; enforce the canonical `Organization Feed Permissions` rules in `data-model.md`.
- [ ] T031 [US3] Implement the separately configured company-network fetch transport and administrator-only selection during preview and edit in `zerver/lib/channel_feeds/fetch.py` and `zerver/actions/channel_feeds.py`; preserve the explicit `ChannelFeed.on_company_network` boundary in `data-model.md` and return a clear error if the dedicated transport is not configured.
- [ ] T032 [US3] Implement consecutive-failure tracking, one failure notice after three failures with status and at most 500 response characters, seven-day pause, and in-place notice updates in `zerver/worker/channel_feeds.py`; follow `ChannelFeed.consecutive_failures`, `ChannelFeed.failure_started_at`, and `ChannelFeed.failure_notice_message` in `data-model.md`.
- [ ] T033 [US3] Add the channel feed list showing name, source host, topic, interval, latest status, creator, pause state, and company-network indicator in `zerver/views/channel_feeds.py`, `web/src/channel_feeds.ts`, `web/templates/channel_feeds/feed_list.hbs`, and `web/styles/channel_feeds.css`.
- [ ] T034 [P] [US3] Document feed list, maintenance, and realm-setting API schemas and add the API changelog entry in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`.
- [ ] T035 [P] [US3] Update the channel feeds user guide with maintenance roles, failure states, and administrator controls in `starlight_help/src/content/docs/channel-feeds.mdx`.

**Checkpoint**: Feed ownership is organization-level, authorized maintainers can safely operate feeds, and administrators can govern access and network classification.

---

## Phase 6: User Story 4 - Move a feed list between organizations (Priority: P3)

**Goal**: Let organization administrators export and import feed settings through OPML 2.0, mapping channels by name and re-entering secrets.

**Independent Test**: Export an organization's feeds, preview the OPML in a second organization, map matched and unmatched channels, import feeds, and confirm secrets are absent and must be re-entered.

### Tests for User Story 4

- [ ] T036 [P] [US4] Add backend coverage for OPML 2.0 export, secret omission, malformed-input validation, channel matching, fallback selection, admin authorization, and credential re-entry in `zerver/tests/test_channel_feed_opml.py`.
- [ ] T037 [P] [US4] Add frontend coverage for export, import preview, channel mapping, fallback selection, and per-entry errors in `web/tests/channel_feed_opml.test.cjs`.

### Implementation for User Story 4

- [ ] T038 [US4] Implement administrator-only OPML 2.0 export with channel names and non-secret authentication configuration in `zerver/views/channel_feeds.py` and `zerver/lib/channel_feeds/opml.py`; omit `ChannelFeed.encrypted_authentication` and all usernames and secret values per `contracts/channel-feeds-http.md`.
- [ ] T039 [US4] Implement bounded OPML parsing, per-entry URL validation, exact channel-name matching, and import preview errors in `zerver/lib/channel_feeds/opml.py` and `zerver/views/channel_feeds.py`.
- [ ] T040 [US4] Implement confirmed OPML import with administrator authorization, explicit fallback channel validation, and feeds awaiting credential re-entry in `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`.
- [ ] T041 [US4] Add administrator export/import controls, mapping preview, fallback selection, and per-entry validation display in `web/src/channel_feed_opml.ts`, `web/templates/channel_feeds/import_export.hbs`, and `web/styles/channel_feeds.css`.
- [ ] T042 [P] [US4] Document OPML import/export schemas and add the API changelog entry in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`.

**Checkpoint**: Administrators can transfer feed configuration between organizations without transferring credentials or creating feeds from unreviewed invalid entries.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete operational reporting and validate the integrated feature against the design scenarios.

- [ ] T043 [P] Add aggregate counts for feeds per organization, posted items, fetch failures by cause, and feed-link requests in `analytics/lib/counts.py` and `analytics/models.py`.
- [ ] T044 Update worker deployment and operator guidance for feed polling, instance disablement, credential-key availability, and company-network transport in `puppet/zulip/templates/supervisor/zulip.conf.template.erb` and `docs/subsystems/queuing.md`.
- [ ] T045 Validate the implemented beta and GA scenarios in `specs/001-channel-feeds/quickstart.md`, including the manual view-menu and management UI checks; resolve any implementation gaps in the referenced feature files before completion.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; parser and configuration work can start immediately.
- **Foundational (Phase 2)**: Depends on Setup; Feed Bot and worker registration block feed-in implementation.
- **User Stories (Phase 3+)**: Start after foundational work. US1 and US2 are independent; US3 depends on US1 feed records and worker behavior; US4 depends on US1 feed records and US3 administrator controls.
- **Polish (Phase 7)**: Depends on the stories included in the delivery milestone.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story. MVP scope.
- **User Story 2 (P1)**: Starts after Phase 2; independent of US1 records and delivery.
- **User Story 3 (P2)**: Depends on US1's `ChannelFeed` and `FeedItem` models, create flow, and poll worker.
- **User Story 4 (P3)**: Depends on US1 feed metadata and US3 administrator authorization and maintenance operations.

### Within Each User Story

- Write the story tests before or alongside implementation and keep each test focused on its independent test criteria.
- Create models and migrations before actions; actions before views and UI integration.
- Add API contract/changelog work with the endpoints it documents.
- Preserve feed IDs, creator references, seen-item history, and secret-handling rules through maintenance and transfer flows.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- In US1, T005 and T006 are independent test-file work; T015 and T016 are independent documentation work after the contract shape is stable.
- In US2, T017 and T018 are independent test-file work; serializers (T021) can proceed alongside model/action work once the contract is agreed.
- In US3, T027 and T028 are independent test-file work; T034 and T035 are independent documentation work.
- In US4, T036 and T037 are independent test-file work; OPML contract documentation (T042) can proceed alongside UI work once the endpoints are defined.
- US1 and US2 can be implemented in parallel after Phase 2; US3 and US4 should follow their stated dependencies.

---

## Parallel Example: User Story 1

```text
Task: T005 backend parsing, preview, credential, identity, and polling tests in zerver/tests/test_channel_feeds.py
Task: T006 frontend preview and create-form tests in web/tests/channel_feeds.test.cjs

After the tests define the expected behavior, independent implementation work can proceed on:
Task: T008 credential encryption in zerver/lib/channel_feeds/credentials.py
Task: T009 feed parsing and identity normalization in zerver/lib/channel_feeds/parser.py and zerver/lib/channel_feeds/identity.py
Task: T014 preview and create UI in web/src/channel_feeds.ts and web/templates/channel_feeds/
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1.
4. Validate preview, initial baseline, and subsequent polling independently using the US1 independent test.
5. Deliver the core feed-in capability; add feed-reader links in the next increment.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Add US1 for channel feed-in and validate it independently.
3. Add US2 for personal and web-public feed links and validate revocation and serialization.
4. Add US3 for shared maintenance and administrator controls.
5. Add US4 for GA OPML transfer.
6. Complete aggregate reporting and the integrated quickstart validation.

### Parallel Team Strategy

After Phase 2, assign US1 and US2 to separate contributors. Begin US3 after US1's models and worker behavior are stable; begin US4 after US1 and US3's feed metadata and administrator authorization are available.

---

## Notes

- `[P]` tasks touch independent files and have no dependency on incomplete tasks.
- `[US1]` through `[US4]` map directly to the prioritized user stories in `spec.md`.
- Model-field citations point to the canonical constraints in `data-model.md`; task descriptions do not duplicate those constraints.
- Beta scope is US1–US3; US4 is the specified general-availability transfer scope.
