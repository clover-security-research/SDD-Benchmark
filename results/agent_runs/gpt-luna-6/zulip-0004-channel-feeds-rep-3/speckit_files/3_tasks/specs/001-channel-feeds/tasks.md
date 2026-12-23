---
description: "Task list for Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: `plan.md`, `spec.md`; supporting decisions and constraints in `research.md`, `data-model.md`, `contracts/`, and `quickstart.md`.

**Tests**: Include backend and web test work in each story, as required by the repository contribution instructions and the story acceptance criteria.

**Organization**: Tasks are grouped by user story. OPML import/export is the P2 general-availability increment; the other stories are P1 beta capabilities.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits separate files and has no dependency on unfinished work.
- **[Story]**: User story served by the task (US1–US5).
- Every task names its implementation or verification file path.

## Phase 1: Setup

**Purpose**: Add the parser dependency needed by the feature.

- [ ] T001 Add the `feedparser` runtime dependency in `pyproject.toml`.

---

## Phase 2: Foundational

**Purpose**: Create persistent feed infrastructure and shared deployment configuration required by the stories.

- [ ] T002 Add `ChannelFeed` and `FeedItemRecord` models in `zerver/models/channel_feeds.py` and the organization permission field on `Realm` in `zerver/models/realms.py`, with migrations under `zerver/migrations/`; define `ChannelFeed` from `data-model.md` fields `ChannelFeed.realm`, `ChannelFeed.destination_stream`, `ChannelFeed.name`, `ChannelFeed.source_url`, `ChannelFeed.encrypted_source_url`, `ChannelFeed.source_host`, `ChannelFeed.authentication_type`, `ChannelFeed.encrypted_authentication`, `ChannelFeed.topic_template`, `ChannelFeed.poll_interval_minutes`, `ChannelFeed.company_network`, `ChannelFeed.created_by`, `ChannelFeed.creator_name`, `ChannelFeed.is_paused`, `ChannelFeed.created_at`, `ChannelFeed.updated_at`, `ChannelFeed.next_fetch_at`, `ChannelFeed.last_fetch_at`, `ChannelFeed.etag`, `ChannelFeed.last_modified`, `ChannelFeed.last_status`, `ChannelFeed.last_error_excerpt`, `ChannelFeed.consecutive_failures`, `ChannelFeed.failure_started_at`, `ChannelFeed.failure_notice_message`, and `ChannelFeed.lease_expires_at`; define `FeedItemRecord` from `data-model.md` fields `FeedItemRecord.channel_feed`, `FeedItemRecord.normalized_identity`, `FeedItemRecord.message`, `FeedItemRecord.first_seen_at`, and `FeedItemRecord.delivery_state`; add `Organization Feed Policy.channel_feed_permission_group` as specified there.
- [ ] T003 Add the optional credential-key setting and operator feature gate defaults in `zproject/default_settings.py`.

**Checkpoint**: Shared persistence, policy storage, and operator configuration are available to story implementation.

---

## Phase 3: User Story 1 — Bring an external feed into a channel (Priority: P1)

**Goal**: Let an authorized member preview, configure, and save RSS, Atom, or JSON Feed sources, then receive deduplicated channel messages on a schedule.

**Independent Test**: Add a readable fixture feed to a test channel, confirm preview shows its three newest items, save it, and confirm only those items are posted initially; verify a later poll does not repost them and that authenticated values never appear in returned data.

### Tests for User Story 1

- [ ] T004 [P] [US1] Add backend coverage in `zerver/tests/test_channel_feeds.py` and web coverage in `web/tests/channel_feeds.test.cjs` for RSS, Atom, and JSON Feed preview, bounded unreadable-response excerpts, authentication redaction, initial three-item seeding, deduplication, and the ten-item delivery cap.

### Implementation for User Story 1

- [ ] T005 [US1] Implement bounded HTTP fetching through `OutgoingSession`, RSS/Atom/JSON Feed parsing, item normalization, conditional requests, and redirect validation in `zerver/lib/channel_feeds.py`.
- [ ] T006 [US1] Implement URL validation, encrypted Basic/header credentials and credential-bearing source URLs, safe host display, and replacement-only secret updates in `zerver/lib/channel_feeds.py`.
- [ ] T007 [US1] Implement authorized preview and create actions, first-fetch seeding, item identity recording, topic substitutions, and message delivery in `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`; document the web operations in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`.
- [ ] T008 [US1] Implement bounded due-feed claiming and worker delivery in `zerver/management/commands/poll_channel_feeds.py` and `zerver/worker/channel_feeds.py`, and register the once-per-minute command in `puppet/zulip/manifests/app_frontend_once.pp`.
- [ ] T009 [US1] Add the add-feed form and preview flow, including permission and unavailable-feature states, in `web/src/channel_feeds.ts` and `web/templates/channel_feed_modal.hbs`.
- [ ] T010 [US1] Add channel-feed setup and credential-safety guidance to `starlight_help/src/content/docs/channel-feed.mdx`.

**Checkpoint**: A member can preview and save a feed, and scheduled polling posts new items once with the specified limits.

---

## Phase 4: User Story 2 — Maintain a channel feed as a team (Priority: P1)

**Goal**: Allow channel members and organization administrators to inspect and manage feeds regardless of creator status, and give the team actionable failure and volume notices.

**Independent Test**: Create a feed, remove its creator's channel subscription, and use another authorized member to list, pause, edit, resume, and delete it; also verify the single failure notice, seven-day auto-pause, and omitted-item summary.

### Tests for User Story 2

- [ ] T011 [P] [US2] Extend `zerver/tests/test_channel_feeds.py` and `web/tests/channel_feeds.test.cjs` to cover channel-member/admin authorization, creator deactivation, edit history preservation, pause/resume/delete, panel fields, failure transitions, and omitted-item summaries.

### Implementation for User Story 2

- [ ] T012 [US2] Implement feed listing and edit, pause, resume, and delete actions with creator, destination-channel-member, and organization-admin authorization in `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`.
- [ ] T013 [US2] Implement consecutive-failure tracking, one editable failure notice, seven-day auto-pause, and recovery behavior in `zerver/lib/channel_feeds.py` and `zerver/worker/channel_feeds.py`.
- [ ] T014 [US2] Add the channel feeds panel with safe source host, topic, status, creator, and company-network indicator in `web/src/channel_feeds.ts` and `web/templates/channel_feeds_panel.hbs`.
- [ ] T015 [US2] Record feed creation, edits, deletion, and lifecycle changes without credentials or sensitive source URL components in `zerver/actions/channel_feeds.py` and `zerver/models/realm_audit_logs.py`.

**Checkpoint**: A channel member other than the creator can operate a feed, and failures remain visible and recoverable.

---

## Phase 5: User Story 3 — Follow a Zulip view in a feed reader (Priority: P1)

**Goal**: Create durable private links and web-public channel/topic links that serve the latest matching Zulip messages as Atom or JSON Feed.

**Independent Test**: Copy links for a channel and a personal view, verify each returns at most 50 newest messages with working message links, then edit/delete a message and confirm the feed updates; verify reset and account deactivation revoke private links.

### Tests for User Story 3

- [ ] T016 [P] [US3] Add link lifecycle, view scope, reset/deactivation, edit/delete freshness, Atom, JSON Feed, and web-public access coverage in `zerver/tests/test_user_feeds.py` and `web/tests/user_feeds.test.cjs`.

### Implementation for User Story 3

- [ ] T017 [US3] Add the `UserFeedLink` model and migration under `zerver/models/channel_feeds.py` and `zerver/migrations/`, following `data-model.md` fields `UserFeedLink.id`, `UserFeedLink.owner`, `UserFeedLink.token_digest`, `UserFeedLink.is_public`, `UserFeedLink.view_kind`, `UserFeedLink.canonical_view`, `UserFeedLink.display_title`, and `UserFeedLink.created_at` and their stated constraints.
- [ ] T018 [US3] Implement server-side canonical view descriptors, private token creation and digest storage, public-link eligibility, and per-user link reset with an audit event in `zerver/lib/user_feeds.py` and `zerver/views/user_feeds.py`.
- [ ] T019 [US3] Implement Atom and JSON Feed 1.1 serialization for the newest 50 matching messages, including authors, avatars, timestamps, permalinks, ETags, and edit/delete state, in `zerver/lib/user_feeds.py`.
- [ ] T020 [US3] Implement private and web-public reader endpoints with fixed-view resolution, access checks, token-safe logging, conditional responses, and at-most-one-minute caching in `zerver/views/user_feeds.py`.
- [ ] T021 [US3] Preserve link targets through channel/topic rename and move actions in `zerver/actions/streams.py` and `zerver/actions/user_topics.py`.
- [ ] T022 [US3] Add copy-feed-link controls to supported channel, topic, personal, direct-message, group-conversation, and search menus in `web/src/stream_popover.ts`, `web/src/topic_popover.ts`, and `web/src/clipboard_handler.ts`; add personal reset controls in `web/src/settings.ts`.

**Checkpoint**: Supported views can be followed by compatible readers, private links remain scoped and durable, and reset revokes the acting user's links.

---

## Phase 6: User Story 4 — Configure feed access and protect private sources (Priority: P1)

**Goal**: Give organization owners/admins control over who can preview or add feeds, expose company-network designation, and enforce instance/plan/key availability.

**Independent Test**: Change the allowed group and verify members outside it cannot preview or add feeds; mark an internal source and verify the designation is visible while Smokescreen policy still governs access; verify disabled-feature and missing-key operations fail with actionable responses.

### Tests for User Story 4

- [ ] T023 [P] [US4] Add permission-group, admin-only designation, feature-disabled, missing-key, and secret-redaction cases to `zerver/tests/test_channel_feeds.py` and `web/tests/channel_feeds.test.cjs`.

### Implementation for User Story 4

- [ ] T024 [US4] Enforce the configured organization group at preview, creation, and feed-management endpoints, and implement owner/admin updates using the realm permission-setting pattern in `zerver/actions/realm_settings.py` and `zerver/views/channel_feeds.py`.
- [ ] T025 [US4] Implement owner/admin company-network designation and feature/plan/key availability checks without bypassing Smokescreen policy in `zerver/actions/channel_feeds.py`, `zerver/lib/channel_feeds.py`, and `zproject/default_settings.py`.
- [ ] T026 [US4] Add organization feed-access settings, company-network controls, and clear unavailable states in `web/src/channel_feeds.ts` and `web/templates/channel_feed_settings.hbs`.
- [ ] T027 [US4] Audit allowed-group and company-network setting changes without recording secrets in `zerver/actions/realm_settings.py` and `zerver/models/realm_audit_logs.py`.

**Checkpoint**: Organization policy is enforced on the server and represented accurately in the web app without changing operator network controls.

---

## Phase 7: User Story 5 — Move feed configurations between organizations (Priority: P2)

**Goal**: Let organization owners/admins export and import non-secret feed configuration using OPML 2.0, with channel matching and fallback assignment.

**Independent Test**: Export a feed list and verify it contains no secret values, import it into another organization, match channels by name, assign a fallback for unmatched entries, and re-enter required credentials.

### Tests for User Story 5

- [ ] T028 [P] [US5] Add OPML import/export, malformed XML, channel matching/fallback, authorization, and secret-redaction coverage in `zerver/tests/test_channel_feeds.py`.

### Implementation for User Story 5

- [ ] T029 [US5] Implement OPML 2.0 export with non-secret settings and redacted credential-bearing addresses in `zerver/lib/channel_feeds.py` and `zerver/views/channel_feeds.py`.
- [ ] T030 [US5] Implement hardened OPML parsing, whole-document validation, channel-name matching, fallback assignment, and credential re-entry state in `zerver/lib/channel_feeds.py` and `zerver/views/channel_feeds.py`.
- [ ] T031 [US5] Add owner/admin import and export controls, unmatched-channel mapping, and credential re-entry prompts in `web/src/channel_feeds.ts` and `web/templates/channel_feed_import.hbs`.

**Checkpoint**: Administrators can move feed configurations between organizations without transferring secrets.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete rollout documentation, operator readiness, and end-to-end validation.

- [ ] T032 [P] Update the user-facing feed and organization export help content in `starlight_help/src/content/docs/channel-feed.mdx` and `starlight_help/src/content/docs/export-your-organization.mdx`.
- [ ] T033 Document credential-key provisioning/rotation, operator network prerequisites, feature enablement, and GA-only OPML rollout in `docs/production/settings.md` and `zproject/default_settings.py`.
- [ ] T034 Run the backend, web, reader-protocol, and manual UI scenarios in `specs/001-channel-feeds/quickstart.md`, recording and resolving any failures in the corresponding implementation and test files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the feed parser dependency.
- **Foundational (Phase 2)**: T002–T003 depend on setup and block all stories.
- **User Stories (Phases 3–7)**: Each depends on the foundation. US1 and US2 share feed ingestion code, so US2 follows US1. US3 and US4 can proceed independently after the foundation when shared-file edits are coordinated. US5 follows US2 and US4 because it exports managed feeds and uses organization-level authorization.
- **Polish (Phase 8)**: Depends on all release-scope stories; the GA-only OPML work can be omitted from a beta delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no other story dependency.
- **US2 (P1)**: Starts after US1's feed model and action foundation; uses existing feed lifecycle and worker code.
- **US3 (P1)**: Starts after Phase 2; independent of channel-feed ingestion.
- **US4 (P1)**: Starts after Phase 2; its server policy checks are shared with US1 and US2, so integrate those checks before enabling the feature.
- **US5 (P2)**: Starts after US2 and US4; OPML is general-availability scope.

### Parallel Opportunities

- T004 can be prepared alongside US1 implementation because it edits test files; implementation tasks within the same `zerver/lib/channel_feeds.py` file should remain sequential.
- US3 reader-link work can proceed alongside US1/US2 after Phase 2, with coordination for the shared `web/src/` modules.
- US4 policy UI and audit tasks can proceed alongside US3; server policy enforcement must be integrated before feed actions are released.
- Within US3, T016 tests and T017 model work can proceed in parallel; T019 serialization and T021 rename/move preservation touch separate files after the model exists.
- US5 test preparation (T028) can proceed while the OPML endpoints are designed; its implementation tasks should follow authorization and feed-management work.

## Parallel Examples per User Story

### User Story 1

```bash
Task: "Add preview and delivery coverage in zerver/tests/test_channel_feeds.py and web/tests/channel_feeds.test.cjs"
Task: "Implement safe source fetching and parsing in zerver/lib/channel_feeds.py"
```

### User Story 2

```bash
Task: "Add lifecycle coverage in zerver/tests/test_channel_feeds.py and web/tests/channel_feeds.test.cjs"
Task: "Implement failure transitions in zerver/lib/channel_feeds.py and zerver/worker/channel_feeds.py"
```

### User Story 3

```bash
# After Phase 2, prepare the link tests and persistence layer in separate files:
Task: "Add reader-link coverage in zerver/tests/test_user_feeds.py and web/tests/user_feeds.test.cjs"
Task: "Add UserFeedLink in zerver/models/channel_feeds.py and its migration under zerver/migrations/"

# After persistence is ready, serializer and rename/move support touch separate modules:
Task: "Implement Atom and JSON Feed serialization in zerver/lib/user_feeds.py"
Task: "Preserve link targets in zerver/actions/streams.py and zerver/actions/user_topics.py"
```

### User Story 4

```bash
Task: "Add policy coverage in zerver/tests/test_channel_feeds.py and web/tests/channel_feeds.test.cjs"
Task: "Add organization access controls in web/src/channel_feeds.ts and web/templates/channel_feed_settings.hbs"
```

### User Story 5

```bash
Task: "Add OPML validation coverage in zerver/tests/test_channel_feeds.py"
Task: "Implement OPML export in zerver/lib/channel_feeds.py and zerver/views/channel_feeds.py"
```

## Implementation Strategy

### MVP First

1. Complete setup and foundational work.
2. Complete US1, including preview, safe credential handling, initial seeding, and scheduled delivery.
3. Validate US1 independently against the fixture scenarios in `specs/001-channel-feeds/quickstart.md`.
4. Add US2 team management, then US3 reader links and US4 organization controls for the beta release.
5. Deliver US5 OPML import/export at general availability.

### Incremental Delivery

1. Foundation → US1 provides the first working feed-to-channel flow.
2. Add US2 so feeds can be operated by the team.
3. Add US3 and US4 as independently verifiable beta increments.
4. Add US5 for the GA release, then complete cross-cutting rollout checks.

## Notes

- `[P]` tasks edit separate files and have no dependency on unfinished work.
- Tests are attached to each story and should cover its independent test criteria.
- `data-model.md` is canonical for constrained fields; implementing model tasks cite the exact fields rather than duplicating their constraint prose.
- Private link tokens and upstream credentials must never enter logs, ordinary API responses, audit entries, or exports.
- The `company_network` designation does not bypass operator-managed Smokescreen policy.
