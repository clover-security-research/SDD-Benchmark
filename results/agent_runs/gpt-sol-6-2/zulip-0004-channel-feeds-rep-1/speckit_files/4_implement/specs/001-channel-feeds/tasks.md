---
description: "Implementation tasks for Channel Feeds"
---

# Tasks — Channel Feeds

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [management contract](contracts/management.md), [reader contract](contracts/reader.md), and [validation quickstart](quickstart.md).

**Format** — Each task has a sequential ID and repository-relative paths. [P] marks work that can run alongside the partner identified below once prerequisites are complete. Story labels map to the specification.

**Task-generation decisions** — Use the existing Zulip toolchain. Include regression tests for the specification's acceptance scenarios and the plan's verification requirements. Where the design specifies a directory, use the feed-specific file names below. Data-model citations use the exact entity and field names from the canonical table, including its prose field names.

## Phase 1 — Setup

- [X] T001 Verify the provisioned Django, Node, worker, and database environment using `tools/provision` and prepare deterministic source fixtures and reader accounts following `specs/001-channel-feeds/quickstart.md`.

## Phase 2 — Foundational

- [X] T002 Add default-on server configuration, the shared self-hosted and Cloud Standard/Plus entitlement predicate, and the separate GA OPML gate in `zproject/default_settings.py` and `zerver/lib/channel_feed_availability.py` (FR-021).
- [X] T003 Add the creation-group configuration and Feed Bot provisioning for eligible existing and new realms in `zerver/models/realms.py`, `zerver/actions/create_realm.py` and additive migrations under `zerver/migrations/`. Implement `Realm.Creation permission group` and `Realm.Feed Bot relationship` per [data-model.md](data-model.md). Reuse existing group and bot provisioning (FR-002, FR-005).
- [X] T004 Add subscription and seen-item models, model exports and additive migrations in `zerver/models/channel_feeds.py`, `zerver/models/__init__.py` and `zerver/migrations/`. Implement `ChannelFeed.ID`, `ChannelFeed.realm`, `ChannelFeed.immutable creator`, `ChannelFeed.destination stream`, `ChannelFeed.resolved name and topic template`, `ChannelFeed.interval`, `ChannelFeed.company-network mark`, `ChannelFeed.sanitized host`, `ChannelFeed.portable URL when safe`, `ChannelFeed.authentication mode`, `ChannelFeed.encrypted secret payload`, `SeenFeedItem.Feed FK`, `SeenFeedItem.digest of normalized GUID/ID or fallback link`, and `SeenFeedItem.optional posted message FK` per [data-model.md](data-model.md).
- [X] T005 Persist indexed scheduling, claim, validator and failure state in `zerver/models/channel_feeds.py` and `zerver/migrations/`. Implement `Fetch state.configuration revision`, `Fetch state.claim identifier and expiry`, `Fetch state.next due time`, `Fetch state.validator source identity`, `Fetch state.ETag`, `Fetch state.Last-Modified`, `Fetch state.last attempt and status`, `Fetch state.failure count and start time`, `Fetch state.optional notice message ID` and `Fetch state.pause reason` per [data-model.md](data-model.md).
- [X] T006 Centralize entitlement, creation and maintenance role checks, current channel visibility, actor send authorization for creation/moves and scheduled bot delivery eligibility in `zerver/lib/channel_feed_access.py` (FR-002, FR-009–012).

## Phase 3 — US1 Bring an external feed into a topic (P1)

**Independent test** — Preview a five-item fixture without posting, save three Feed Bot messages, then add one item and verify one delivery after creator deactivation. Verify safe diagnostics for a non-feed response.

- [X] T007 [P] [US1] Add management contract and delivery tests for create/preview, supported formats, empty and short feeds, private destinations, creator deactivation, 304s, concurrent checks, overflow and safe diagnostics in `zerver/tests/test_channel_feeds.py`.
- [X] T008 [P] [US1] Add creation and rendered preview UI tests for both entry points, channel defaults and plain-text errors in `web/tests/channel_feeds.test.cjs`.
- [X] T009 [P] [US1] Implement RSS, Atom and JSON Feed parsing, item identity, ordering, topic expansion and Zulip Markdown formatting using existing helpers in `zerver/lib/channel_feed_items.py` (FR-001, FR-003, FR-007).
- [X] T010 [P] [US1] Implement shared source fetch, deployment-key encryption, portable address classification, credential origin binding, redirect and validator checks, response/time bounds and sanitized diagnostics in `zerver/lib/channel_feed_fetch.py` using `zerver/lib/outgoing_http.py` and `zproject/default_settings.py` (FR-004, FR-006, FR-013).
- [X] T011 [US1] Implement authorized preview and atomic save, private-channel bot subscription, seed posting, older-item suppression, create audit and safe settings projection in `zerver/actions/channel_feeds.py` after T009 and T010 (FR-004–005, FR-009, FR-013, FR-023).
- [X] T012 [US1] Implement bounded minute dispatch, staggered due times, expiring fenced claims, 304 handling and atomic deduplicated delivery with overflow and deferred blocked destinations in `zerver/management/commands/dispatch_channel_feeds.py`, `zerver/worker/queue_processors.py`, `zerver/actions/channel_feed_delivery.py` and `puppet/zulip/files/cron.d/channel-feeds` (FR-006–007, FR-009, FR-021).
- [X] T013 [US1] Expose authenticated create and preview and the administrative creation-group setting in `zerver/views/channel_feeds.py`, `zerver/views/realm.py` and `zproject/urls.py` (FR-002–005).
- [X] T014 [US1] Add the channel and organization entry points, shared setup modal, creation-group UI and rendered preview in `web/src/channel_feeds.ts`, `web/src/stream_popover.ts`, `web/src/settings_org.ts` and `web/templates/channel_feed_modal.hbs` (FR-002–004).
- [X] T015 [US1] Add the RSS help migration handoff from an eligible active bot in `zerver/views/documentation.py`, `templates/zerver/integrations/doc.html` and `web/src/channel_feeds.ts`. Prefill authorized known values and use the ordinary review/save flow while leaving the existing poller active (FR-022).

## Phase 4 — US2 Maintain a channel feed (P1)

**Independent test** — With a seeded subscription, a noncreator subscriber can pause, edit and resume while retaining seen history. Three failures create one notice, and seven continuous days pause the feed and update that notice.

- [X] T016 [P] [US2] Add list, patch and delete contract tests for current access, stale revisions, failed source changes, credential retain/clear/replacement, filtered move events and failure recovery in `zerver/tests/test_channel_feeds.py`.
- [X] T017 [P] [US2] Add settings and live-update tests for edit, pause/resume, delete, moves and channel access loss in `web/tests/channel_feeds.test.cjs`.
- [X] T018 [US2] Implement failure streak transitions, bounded one-time notice and seven-day auto-pause/update in `zerver/actions/channel_feed_delivery.py`, preserving unseen items and deferring notices when the destination is blocked (FR-008).
- [X] T019 [US2] Implement list, edit, move, pause/resume and delete workflows with verified source replacement, revision conflicts, claim invalidation, validator reset, preserved history and secret-free audit in `zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py` and `zproject/urls.py` (FR-010–013, FR-023).
- [X] T020 [US2] Emit post-commit safe events to current authorized recipients, including ID-only removal for old-only viewers on moves, in `zerver/actions/channel_feeds.py`, `zerver/lib/events.py` and `zerver/lib/event_types.py` (FR-011, FR-013).
- [X] T021 [US2] Add organization and channel listings, channel menu settings link, edit controls and access-loss/event handling in `web/src/channel_feeds.ts`, `web/src/server_events_dispatch.ts`, `web/src/stream_settings_ui.ts`, `web/src/stream_popover.ts` and `web/templates/channel_feed_list.hbs` (FR-010–011).

## Phase 5 — US3 Follow a Zulip view in a reader (P1)

**Independent test** — Compare sessionless Atom and JSON entries against member, guest and spectator views. Verify continuity after moves and renames, empty results after access loss, and rejection after reset or deactivation, including conditional requests.

- [X] T022 [P] [US3] Add issue/reset/read contract tests for all narrow kinds, signing and realm isolation, spectator restrictions, topic continuity, edit/delete, cache revalidation, access changes and revocation in `zerver/tests/test_feed_links.py`.
- [X] T023 [P] [US3] Add Copy feed link and personal-settings reset UI tests in `web/tests/feed_links.test.cjs`.
- [X] T024 [US3] Persist and resolve stable topic references, update them transactionally on whole-topic rename, move or merge, and rotate account generations on deactivation in `zerver/models/feed_links.py`, `zerver/models/users.py`, `zerver/models/__init__.py`, `zerver/migrations/`, `zerver/actions/message_edit.py` and `zerver/actions/users.py`. Implement `Topic reference.Realm`, `Topic reference.opaque ID`, `Topic reference.current stream and subject`, `Topic reference.optional merge target` and `Account feed generation.Per-user opaque generation` per [data-model.md](data-model.md) (FR-016).
- [X] T025 [US3] Implement canonical narrow signing, sessionless authentication, current account and spectator narrow queries, reset audit and reader/issue/reset routing in `zerver/lib/feed_links.py`, `zerver/lib/narrow.py`, `zerver/lib/url_decoding.py`, `zerver/views/feed_links.py` and `zproject/urls.py`. Implement `Reader link and cache.Signed or spectator URL`, `Reader link and cache.authorization scope`, `Reader link and cache.canonical narrow`, `Reader link and cache.optional stable topic reference` and `Reader link and cache.format` per [data-model.md](data-model.md) (FR-014–016, FR-023).
- [X] T026 [US3] Serialize authorized projections with stable IDs and protected attachment URLs. Reuse the serialized body and validate ETags only after current authorization and projection selection. Implement `Reader link and cache.authorized result fingerprint` per [data-model.md](data-model.md) in `zerver/lib/feed_link_rendering.py` and integrate with `zerver/views/feed_links.py` (FR-017–018).
- [X] T027 [P] [US3] Add Copy feed link actions for accessible narrows and reset in personal settings in `web/src/feed_links.ts`, `web/src/message_view_header.ts`, `web/src/settings.ts`, `web/templates/message_view_header.hbs` and `web/templates/settings/feed_settings.hbs` after T025 (FR-014–016).
- [X] T028 [P] [US3] Suppress sensitive reader URL and referrer data from proxy and application reporting and apply reader response privacy headers in `puppet/zulip/files/nginx/zulip-include-frontend/app` and `zerver/middleware.py` after T025 (FR-018).

## Phase 6 — US4 Subscribe to a company-network feed (P2)

**Independent test** — With an authorized internal fixture, preview and poll as an administrator, observe the building icon, and verify setting or clearing the mark is rejected for non-administrators.

- [X] T029 [P] [US4] Extend management tests for admin-only marks, operator policy and preview/worker parity in `zerver/tests/test_channel_feeds.py`.
- [X] T030 [P] [US4] Test administrator field visibility and building indicator in `web/tests/channel_feeds.test.cjs`.
- [X] T031 [US4] Enforce admin-only mark changes and organization/destination-scoped operator proxy policy in `zerver/lib/channel_feed_access.py`, `zerver/lib/channel_feed_fetch.py`, `zerver/actions/channel_feeds.py` and `zproject/default_settings.py`. Apply it to every redirect and fetch path and audit mark changes (FR-012–013, FR-023).
- [X] T032 [US4] Expose the administrator setting and building icon in `web/src/channel_feeds.ts`, `web/templates/channel_feed_modal.hbs` and `web/templates/channel_feed_list.hbs` (FR-012).

## Phase 7 — US5 Move subscriptions between organizations (P3)

**Independent test** — Round-trip a Zulip export, import generic reader OPML with name matching and fallback, and verify duplicate reporting, atomic invalid-file rejection and paused entries awaiting credentials.

- [X] T033 [P] [US5] Add import/export contract tests for admin and GA gates, invalid documents, duplicates, portable settings, fallback, paused entries and first-poll seed limits in `zerver/tests/test_channel_feed_opml.py`.
- [X] T034 [P] [US5] Add import/export form and outcome presentation tests in `web/tests/channel_feed_opml.test.cjs`.
- [X] T035 [US5] Implement bounded whole-document OPML validation and serialization, permitted case-insensitive channel mapping and fallback, normalized duplicates, credential-free export and paused/poll-ready imports in `zerver/lib/channel_feed_opml.py` and `zerver/actions/channel_feed_opml.py`. Implement `OPML entry.Name`, `OPML entry.portable address`, `OPML entry.destination name`, `OPML entry.topic`, `OPML entry.interval`, `OPML entry.auth mode` and `OPML entry.optional replacement-required marker` per [data-model.md](data-model.md) (FR-019–020).
- [X] T036 [US5] Add GA-gated administrator endpoints and organization import/export controls in `zerver/views/channel_feed_opml.py`, `zproject/urls.py`, `web/src/channel_feed_opml.ts` and `web/templates/channel_feed_opml.hbs` (FR-019–021).

## Phase 8 — Polish and cross-cutting verification

- [X] T037 [P] Publish endpoint, event and release documentation in `zerver/openapi/zulip.yaml`, `api_docs/changelog.md` and `starlight_help/src/content/docs/channel-feeds.md`, including beta and GA availability and the RSS migration handoff.
- [X] T038 [P] Add secret-free realm metrics for feed counts, daily delivery and reader requests, bounded failure categories and serialized reuse measured separately from 304s in `analytics/lib/counts.py` and `zerver/lib/channel_feed_metrics.py`. Wire collectors into delivery and reader modules (FR-023, SC-004–005).
- [ ] T039 Run scoped backend, Node, lint and manual UI checks, then exercise release gating, secrecy, access, controlled load and usability following `specs/001-channel-feeds/quickstart.md` and `.claude/rules/ui-testing.md`. Verify SC-001–003 and SC-006 and establish the post-GA measurement plan for SC-004–005.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US4 → US5. US4 extends the shared US1 fetch and US2 maintenance paths. US5 reuses the creation, maintenance and credential rules and requires the separate GA gate.
- Foundation → US3. US3 can progress alongside inbound work. Sequence edits to `zproject/urls.py`, `zerver/models/__init__.py` and migration numbering when integrating branches.
- Write each story's tests before its implementation. Within a story follow model, service, endpoint and UI dependency order. T039 follows implementation, documentation and instrumentation.

## Parallel execution examples

| Story | Independent work |
| --- | --- |
| US1 | T007 and T008 in separate test files. After tests are written, T009 and T010 can proceed independently. |
| US2 | T016 backend contract cases and T017 web settings cases. |
| US3 | T022 reader contract tests and T023 web action tests. After T025, T027 web actions and T028 logging/privacy can run alongside T026 rendering. |
| US4 | T029 operator-policy tests and T030 UI tests. |
| US5 | T033 OPML contract tests and T034 web tests. |

## Implementation strategy

1. Complete setup, foundation and US1 for the first independently verifiable increment.
2. Complete US2 and US4 on the inbound path and US3 on the reader path. Release inbound and outbound together on March 29, 2027, after their applicable release checks pass.
3. Enable the separately gated US5 increment for June 7, 2027 GA after validating OPML portability, pending setup and deduplication.


## Implementation verification

- Local verification covers Django and OpenAPI checks, Node tests, TypeScript and scoped lint, and the setup dialog in a desktop browser and a 480-pixel viewport. The dispatcher test uses 300 due subscriptions to check the batch cap and claim retention.
- T039 remains open for the combined source and reader load run against an operator-approved proxy and for design-partner usability sessions. Local dispatcher and reader tests exercise parts of those scenarios.
- For post-GA reporting, use daily active feed counts for eligible organization adoption. Report authorized serialized-body reuse separately from conditional 304 responses. Compare adoption and RSS support tickets at GA plus 90 days with the immediately preceding comparable 90-day baseline.
