---
description: "Task list for Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Include backend, API, and frontend tests because the plan and required user-story validation scenarios explicitly call for them.

**Organization**: Tasks are grouped by user story. User Story 1 and User Story 2 deliver the beta feature; User Story 3 includes organization governance and the planned general-availability portability milestone.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they use different files and have no unfinished dependencies.
- **[Story]**: The user story implemented by the task (US1, US2, or US3).
- Every task includes its target file path.

## Phase 1: Setup

**Purpose**: Prepare the shared dependency and feature availability gate.

- [X] T001 [P] Review feedparser dependency, license, and security posture, then add and pin it in `pyproject.toml` and `uv.lock`.
- [X] T002 [P] Add the Standard/Plus hosted-plan and self-managed operator feature gate in `zerver/lib/channel_feed_config.py` and `docs/production/system-configuration.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared feature availability and credential-protection infrastructure before story implementation.

- [X] T003 Implement the shared versioned encryption-key access helper for feed credentials and reader-link secrets in `zerver/lib/feed_secrets.py`.

**Checkpoint**: Shared feature availability and secret handling are ready; the user stories can proceed independently.

---

## Phase 3: User Story 1 - Bring external updates into a channel (Priority: P1) 🎯 MVP

**Goal**: Let authorized users preview, create, schedule, and maintain organization-owned external feeds that post deduplicated messages into channels.

**Independent Test**: Preview and save a supported feed, confirm only its newest three entries are initially posted, then add an entry and confirm scheduled polling posts it. Verify a different channel subscriber can maintain the feed and that failed fetches, credentials, and company-network access follow the specified limits.

### Tests for User Story 1

- [X] T004 [P] [US1] Add backend tests for RSS, Atom, and JSON Feed normalization; preview formatting and bounded errors; HTTP redirect, destination, timeout, and response-size limits in `zerver/tests/test_channel_feeds.py`.
- [X] T005 [P] [US1] Add backend tests for feed creation, initial three-item posting, deduplication, polling limits, failure notices, permissions, audit redaction, and maintenance in `zerver/tests/test_channel_feed_actions.py`.
- [X] T006 [P] [US1] Add frontend tests for preview, create/edit, pause/resume, and channel feed-list behavior in `web/tests/channel_feeds.test.cjs`.

### Implementation for User Story 1

- [X] T007 [US1] Add the organization-feed model and its migration in `zerver/models/channel_feeds.py` and `zerver/migrations/<next_migration>_channel_feeds.py`; implement every field and invariant defined by `data-model.md` `Organization feed.realm`, `Organization feed.creator`, `Organization feed.name`, `Organization feed.url`, `Organization feed.stream`, `Organization feed.topic_template`, `Organization feed.interval_minutes`, `Organization feed.auth_type`, `Organization feed.auth_username`, `Organization feed.auth_header_name`, `Organization feed.auth_secret_ciphertext`, `Organization feed.auth_key_version`, `Organization feed.company_network`, `Organization feed.state`, `Organization feed.created_at`, `Organization feed.updated_at`, `Organization feed.next_fetch_at`, `Organization feed.fetch_lease_expires_at`, `Organization feed.last_fetch_at`, `Organization feed.last_fetch_status`, `Organization feed.consecutive_failures`, `Organization feed.failure_started_at`, `Organization feed.last_error_status`, `Organization feed.last_error_excerpt`, and `Organization feed.failure_notice_message`.
- [X] T008 [US1] Add the feed-item model and migration in `zerver/models/channel_feeds.py` and `zerver/migrations/<next_migration>_channel_feed_items.py`, following `data-model.md` `Feed item.feed`, `Feed item.item_key_hash`, `Feed item.message`, and `Feed item.first_seen_at` for uniqueness, nullable message association, and initial-seen history.
- [X] T009 [US1] Implement bounded HTTP(S) fetching, redirect and destination revalidation, company-network fetch handling, credential encryption through `zerver/lib/feed_secrets.py`, and RSS/Atom/JSON Feed parsing in `zerver/lib/channel_feeds.py`.
- [X] T010 [US1] Implement entry normalization, topic-template expansion, Zulip Markdown message rendering, stable item-key generation, initial three-item handling, ten-item polling limit, overflow summaries, and failure-notice formatting in `zerver/lib/channel_feeds.py` and `zerver/actions/channel_feeds.py`.
- [X] T011 [US1] Implement authorized create, update, pause, resume, delete, creator attribution, and secret-safe audit events in `zerver/actions/channel_feeds.py`.
- [X] T012 [US1] Implement preview and feed-management endpoints, channel-scoped listing, response redaction, permission checks, and the feature gate from `zerver/lib/channel_feed_config.py` in `zerver/views/channel_feeds.py`; register routes in `zproject/urls.py`.
- [X] T013 [US1] Add due-feed claiming, one-minute enqueue scheduling, RabbitMQ worker processing, lease recovery, and production queue/cron configuration in `zerver/management/commands/fetch_channel_feeds.py`, `zerver/worker/channel_feeds.py`, `zerver/worker/queue_processors.py`, and `puppet/zulip/manifests/app_frontend_once.pp`.
- [X] T014 [US1] Add channel feed-list and create/edit dialogs, including address host, topic, fetch health, creator, and company-network indication, in `web/src/channel_feeds.ts`, `web/templates/stream_settings/channel_feeds.hbs`, and the existing channel settings integration in `web/src/stream_settings_ui.ts`.
- [X] T015 [US1] Document preview, list, create, update, and delete request/response schemas in `zerver/openapi/zulip.yaml` and add their API changelog entries in `api_docs/changelog.md`.
- [X] T016 [US1] Update the channel-feed help article with feed setup, permissions, credentials, polling, and troubleshooting behavior in `starlight_help/src/content/docs/channel-feed.mdx`.
- [X] T017 [US1] Complete the channel-feed browser validation flow for preview, initial posting, scheduled updates, subscriber maintenance, and company-network marking using `specs/001-channel-feeds/quickstart.md` and record any required UI fixes in the relevant `web/` files.

**Checkpoint**: User Story 1 works independently: authorized users can add and maintain feeds, new source entries arrive on schedule, and initial and subsequent posting rules are respected.

---

## Phase 4: User Story 2 - Follow a Zulip view in a feed reader (Priority: P2)

**Goal**: Provide revocable personal links and currently web-public links that serialize exactly one Zulip view as Atom or JSON Feed.

**Independent Test**: Create links for a topic, personal view, and web-public channel/topic; retrieve the feeds without a Zulip session; verify view scope, message updates/deletions, stable resolution after renames and subscription changes, public visibility rechecks, and denial after reset or deactivation.

### Tests for User Story 2

- [X] T018 [P] [US2] Add backend tests for saved-view authorization, stable topic selectors, reset/deactivation revocation, public visibility, no-store caching, and access-log redaction in `zerver/tests/test_view_feeds.py`.
- [X] T019 [P] [US2] Add Atom and JSON Feed contract tests for message limits, metadata, edits/deletions, ETags, and non-disclosing errors in `zerver/tests/test_view_feed_serialization.py`.
- [X] T020 [P] [US2] Add frontend tests for copying personal/public Atom and JSON Feed links and resetting personal links in `web/tests/view_feeds.test.cjs`.

### Implementation for User Story 2

- [X] T021 [US2] Add the view-feed-link model and migration in `zerver/models/channel_feeds.py` and `zerver/migrations/<next_migration>_view_feed_links.py`, following `data-model.md` `View feed link.realm`, `View feed link.access_type`, `View feed link.owner`, `View feed link.route_id`, `View feed link.credential_digest`, `View feed link.credential_ciphertext`, `View feed link.credential_key_version`, `View feed link.view_kind`, `View feed link.view_spec`, `View feed link.created_at`, and `View feed link.revoked_at`.
- [X] T022 [US2] Implement link creation/copy, personal-link credential generation and validation using `zerver/lib/feed_secrets.py`, reset/deactivation revocation, public-link selection, and secret-safe audit actions in `zerver/actions/view_feeds.py`.
- [X] T023 [US2] Implement canonical saved-view resolution, topic rename/move selector updates, and current-message query helpers in `zerver/lib/view_feeds.py` and `zerver/actions/message_edit.py`.
- [X] T024 [US2] Implement Atom and JSON Feed 1.1 serialization for the 50 newest current messages, validators, visibility checks, rate limits, and personal/public cache headers in `zerver/lib/view_feeds.py` and `zerver/views/view_feeds.py`.
- [X] T025 [US2] Register link creation, reset, and Atom/JSON reader routes in `zerver/views/view_feeds.py` and `zproject/urls.py`; enforce the feature gate from `zerver/lib/channel_feed_config.py` and keep responses non-revealing for malformed, revoked, inactive-owner, or inaccessible links.
- [X] T026 [US2] Redact personal feed-link credentials from request access logs in `puppet/zulip/files/nginx/zulip-include-frontend/app` and from application logging/error reporting in `zerver/views/view_feeds.py`.
- [X] T027 [US2] Add copy-link and reset-link actions to channel, topic, and view menus in `web/src/stream_popover.ts`, `web/src/topic_popover.ts`, `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`, and `web/templates/popovers/left_sidebar/left_sidebar_topic_actions_popover.hbs`.
- [X] T028 [US2] Document feed-link creation and reset endpoints in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`.
- [X] T029 [US2] Update `starlight_help/src/content/docs/channel-feed.mdx` with personal/public feed-link behavior, supported reader formats, reset steps, and privacy expectations.
- [X] T030 [US2] Complete public and personal reader validation, including link copy, reset, deactivation, rename/move, visibility, and message edit/delete scenarios, using `specs/001-channel-feeds/quickstart.md` and record any required UI fixes in the relevant `web/` files.

**Checkpoint**: User Story 2 works independently: readers receive only the linked current view, personal links are revocable, and public links are served only while the view remains web-public.

---

## Phase 5: User Story 3 - Govern and move an organization's feeds (Priority: P3)

**Goal**: Let administrators govern who creates and manages feeds, import/export definitions at general availability, and replace legacy `zulip_rss` configuration through a single migration flow.

**Independent Test**: Change the feed-creator group and verify authorization; manage feeds across channels as an administrator; export definitions without secrets; import matching and unmatched channel entries with a fallback channel and required secret re-entry; then replace a legacy bot using its migration payload without re-entering source/destination details.

### Tests for User Story 3

- [X] T031 [P] [US3] Add backend tests for feed-creation policy, organization-wide administrator operations, permission changes, and audit events in `zerver/tests/test_channel_feed_policy.py`.
- [X] T032 [P] [US3] Add OPML 2.0 import/export tests for valid, invalid, duplicate, unmatched-channel, authentication-metadata, and secret-redaction cases in `zerver/tests/test_channel_feed_opml.py`.
- [X] T033 [P] [US3] Add frontend tests for organization policy controls and OPML import/export mapping and validation in `web/tests/channel_feed_admin.test.cjs`.

### Implementation for User Story 3

- [X] T034 [US3] Add the organization feed-creator user-group policy field and migration, defaulting to all members as specified in `data-model.md` `Feed access policy`, in `zerver/models/realms.py` and `zerver/migrations/<next_migration>_channel_feed_policy.py`.
- [X] T035 [US3] Implement policy changes, organization-wide feed listing and maintenance, authorization checks, and secret-free audit events in `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`.
- [X] T036 [US3] Add organization-level feed policy and administration controls in `web/src/channel_feed_settings.ts`, `web/templates/organization_settings/channel_feed_settings.hbs`, and the existing organization settings integration in `web/src/settings_org.ts`.
- [X] T037 [US3] Implement OPML 2.0 export of definitions and non-secret authentication metadata in `zerver/lib/channel_feed_opml.py` and `zerver/views/channel_feeds.py`, excluding every saved secret and ciphertext.
- [X] T038 [US3] Implement OPML validation/import, channel-name matching, fallback-channel assignment, duplicate handling, and required secret re-entry in `zerver/lib/channel_feed_opml.py` and `zerver/views/channel_feeds.py`.
- [X] T039 [US3] Add administrator OPML import/export controls and per-entry validation results in `web/src/channel_feed_settings.ts` and `web/templates/organization_settings/channel_feed_settings.hbs`.
- [X] T040 [US3] Implement the legacy `zulip_rss` replacement flow from the migration payload defined in `specs/001-channel-feeds/research.md`, preserving source and destination details while creating channel feeds in `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`.
- [X] T041 [US3] Document organization policy, OPML portability, secret re-entry, and legacy `zulip_rss` replacement in `starlight_help/src/content/docs/channel-feed.mdx` and `starlight_help/src/content/docs/add-a-bot-or-integration.mdx`.
- [X] T042 [US3] Document organization policy and GA OPML endpoint schemas in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`.

**Checkpoint**: User Story 3 works independently: administrators can govern organization feeds, and portability/replacement preserves definitions without exporting secrets.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Close shared documentation, operational, accessibility, and performance requirements across the delivered stories.

- [X] T043 [P] Add queue operation, encryption-key lifecycle, feed URL logging redaction, and feature availability guidance to the relevant operator documentation under `docs/`.
- [X] T044 [P] Add end-to-end API and user documentation cross-links for channel feeds and reader links in `api_docs/` and `starlight_help/src/content/docs/channel-feed.mdx`.
- [X] T045 Validate the representative hundreds-of-feeds/readers p95 target, polling delay target, and ordinary-message traffic impact using the performance procedure in `specs/001-channel-feeds/quickstart.md`; fix bottlenecks in `zerver/lib/channel_feeds.py`, `zerver/lib/view_feeds.py`, or `zerver/worker/channel_feeds.py`.
- [X] T046 Review and complete desktop UI accessibility, narrow/wide layout, and light/dark theme checks for feed management and view-menu actions using the applicable UI checklist in `.claude/rules/ui-testing.md` and relevant files under `web/`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 are independent setup tasks.
- **Foundational (Phase 2)**: T003 depends on T002 and blocks all story work until feed availability is gated consistently.
- **User Stories (Phase 3+)**: US1, US2, and US3 can proceed independently after T003; each story's tests and implementation tasks follow their numbered order where they share files or data.
- **Polish (Phase 6)**: Depends on the stories being delivered; T043 and T044 can proceed in parallel.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. It owns inbound feed storage, fetching, message posting, and channel management.
- **User Story 2 (P2)**: Starts after T003. It owns saved-view links and Atom/JSON reader responses and does not depend on US1's feed polling.
- **User Story 3 (P3)**: Starts after T003. It adds governance to US1's feed records and can implement the GA OPML/replacement scope after US1's management endpoints exist; its policy and GA work are separable internally.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- Within each story, the backend and frontend test files can be prepared in parallel (T004–T006, T018–T020, and T031–T033).
- US1, US2, and the independent policy work in US3 can be assigned in parallel after T003; the OPML and legacy replacement tasks in US3 depend on US1's feed model and management actions.
- T043 and T044 can run in parallel after implementation work is complete.

## Parallel Example: User Story 1

```bash
# Prepare independent test coverage together:
Task: "Add backend parser and network-boundary tests in zerver/tests/test_channel_feeds.py"
Task: "Add backend action and polling tests in zerver/tests/test_channel_feed_actions.py"
Task: "Add preview and management UI tests in web/tests/channel_feeds.test.cjs"
```

## Parallel Example: User Story 2

```bash
# Prepare independent reader contract and UI test coverage together:
Task: "Add saved-view authorization tests in zerver/tests/test_view_feeds.py"
Task: "Add Atom/JSON Feed contract tests in zerver/tests/test_view_feed_serialization.py"
Task: "Add reader-link UI tests in web/tests/view_feeds.test.cjs"
```

## Parallel Example: User Story 3

```bash
# Prepare independent policy, OPML, and administrator UI tests together:
Task: "Add policy tests in zerver/tests/test_channel_feed_policy.py"
Task: "Add OPML tests in zerver/tests/test_channel_feed_opml.py"
Task: "Add administrator UI tests in web/tests/channel_feed_admin.test.cjs"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete Phase 3, User Story 1.
3. Validate preview, initial posting, scheduled polling, and subscriber maintenance independently.
4. Deliver the inbound channel-feed beta increment.

### Incremental Delivery

1. Complete US1 for inbound feed management and posting.
2. Complete US2 for revocable/public reader links and feed serialization.
3. Complete US3 governance, followed by its GA OPML and legacy replacement tasks.
4. Complete shared performance and documentation work in Phase 6.

## Notes

- `[P]` marks work that uses different files and has no dependency on unfinished tasks.
- Story labels trace each implementation and test task to a user story.
- OPML import/export is retained as a US3 general-availability milestone, as scoped in `plan.md` and `spec.md`.
- The legacy replacement implementation consumes the migration payload approach selected in `research.md`; it does not assume the Zulip server can read an external bot's private configuration.
- Secret values, ciphertext, and personal reader-link credentials must not appear in API responses, audit history, logs, telemetry, errors, or exports.
