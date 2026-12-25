# Tasks: Channel Feeds

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/channel-feeds.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at the repository root. New files use proposed names. [P] marks independent work within a ready group. US labels follow spec.md. Model citations use the exact field descriptions after the entity name where the model supplies prose. The source and health rows belong to ChannelFeed.

For each API task include its tests and examples, update zerver/openapi/zulip.yaml and api_docs/changelog.md together via tools/create-api-changelog, and annotate the feature level. Apply contract authentication, rate limits, response allowlists and error codes throughout. Pair UI work with translations, keyboard support and Node coverage. Run relevant tests and lint before each coherent commit.

## Phase 1: Setup

- [X] T001 [P] Verify the dependencies in pyproject.toml and provision the two-realm environment, synthetic fixtures and clock described in specs/001-channel-feeds/quickstart.md.
- [X] T002 [P] Define the server switch, dedicated queue and default-deny routing settings in zproject/default_settings.py and document operator overrides in zproject/prod_settings_template.py.

## Phase 2: Foundational prerequisites

- [X] T003 Implement shared Cloud tier, sponsored Standard, self-hosted and disablement checks in zerver/lib/channel_feeds/access.py and test retained configuration in zerver/tests/test_channel_feeds.py.
- [X] T004 Register capabilities in zerver/lib/events.py and define safe audit actions and payload construction in zerver/models/realm_audit_logs.py and zerver/actions/channel_feed_audit.py per data-model.md `RealmAuditLog.Actor`, `RealmAuditLog.realm`, `RealmAuditLog.feed ID where applicable`, `RealmAuditLog.action` and `RealmAuditLog.changed field names only`.
- [X] T005 Implement shared request and exception log redaction for source inputs and bearer links in zerver/lib/request.py and deployment access logs in puppet/zulip/templates/nginx.conf.template.erb using synthetic leak checks in zerver/tests/test_channel_feed_logging.py.

**Gate** — Confirm unavailable realms expose no usable capabilities and sensitive requests leave no credentials or reader URLs in logs.

## Phase 3: User Story 1 - Subscribe a topic to updates (P1, MVP)

**Goal** — Preview and deliver ordinary feeds safely. **Independent test** — Preview five items without posting, save, refresh twice and add one item. Expect three matching posts then one new post. Retry a login response with authentication.

### Tests

- [X] T006 [P] [US1] Cover realm permission PATCH, preview and create contracts, eligibility, private channels, missing key, protected inputs and safe diagnostics in zerver/tests/test_channel_feeds.py.
- [X] T007 [P] [US1] Exercise every format, ordering, templates, hostile content, redirects, deadlines, byte caps and conditional responses in zerver/tests/test_channel_feed_sources.py.
- [X] T008 [P] [US1] Test simultaneous claims, rollback, expiry, disablement, empty initialization, disappearing items and twelve-item overflow in zerver/tests/test_channel_feed_delivery.py.
- [ ] T009 [P] [US1] Cover permission visibility, defaults, preview retry and write-only controls in web/tests/channel_feed_form.test.cjs.

### Implementation

- [X] T010 [US1] Add the group setting in zerver/models/realms.py and zerver/actions/create_realm.py with nullable addition, batched backfill and enforcement in zerver/migrations/0819_feed_group.py, zerver/migrations/0820_backfill_feed_group.py and zerver/migrations/0821_require_feed_group.py per data-model.md `Realm.can_add_feeds_group`.
- [X] T011 [US1] Define and export persistent ownership, destination, list indexes and lifecycle state in zerver/models/channel_feeds.py and zerver/models/__init__.py per data-model.md `ChannelFeed.Primary key`, `ChannelFeed.realm`, `ChannelFeed.immutable creator ID and attribution snapshot`, `ChannelFeed.nullable Stream FK with SET_NULL`, `ChannelFeed.name`, `ChannelFeed.topic template`, `ChannelFeed.interval minutes`, `ChannelFeed.paused flag and reason`, `ChannelFeed.initialized flag`, `ChannelFeed.revision` and `ChannelFeed.creation time`.
- [X] T012 [US1] Add source storage in zerver/models/channel_feeds.py per data-model.md `ChannelFeed.Safe host`, `ChannelFeed.public URL if demonstrably safe`, `ChannelFeed.auth kind`, `ChannelFeed.encrypted protected URL/login/header material`, `ChannelFeed.internal flag and approval bound to endpoint, realm and destination audience`, `ChannelFeed.conditional ETag` and `ChannelFeed.Last-Modified`.
- [X] T013 [US1] Add dispatch indexes and health state in zerver/models/channel_feeds.py per data-model.md `ChannelFeed.next_due`, `ChannelFeed.claim UUID and expiry`, `ChannelFeed.last attempt/success`, `ChannelFeed.safe status`, `ChannelFeed.skipped count`, `ChannelFeed.first failure time`, `ChannelFeed.consecutive count` and `ChannelFeed.nullable notice message ID`.
- [X] T014 [US1] Implement durable identity and uniqueness in zerver/models/channel_feeds.py and generate zerver/migrations/0822_channel_feeds.py for both models per data-model.md `SeenItem.Feed FK with cascade`, `SeenItem.digest of case-sensitive GUID/ID or fallback link`, `SeenItem.first_seen` and `SeenItem.nullable resulting message ID`.
- [X] T015 [P] [US1] Provision installation and upgrade keys in scripts/setup/generate_secrets.py and implement Fernet protection, ambiguous URL classification, header validation, replacement, removal and reflected-secret filtering in zerver/lib/channel_feeds/credentials.py.
- [X] T016 [P] [US1] Normalize all FR-003 versions with defusedxml and JSON in zerver/lib/channel_feeds/parse.py, counting skips and deduplicating before stable dated and undated ordering.
- [X] T017 [P] [US1] Wire owner/admin realm PATCH, registration and group validation in zerver/views/realm.py and zerver/lib/events.py and enforce add and preview permission in zerver/lib/channel_feeds/access.py.
- [X] T018 [US1] Build cancellable OutgoingSession transport in zerver/lib/channel_feeds/fetch.py with public-only connection enforcement in development and production, per-hop checks, FR-008 total limits, no cookies or automatic retries, approved permanent redirects, origin protection, scoped validators and safe FR-006 errors.
- [X] T019 [US1] Share draft defaults, topic expansion and post-expansion policy checks in zerver/lib/channel_feeds/drafts.py and FR-010 rendering in zerver/lib/channel_feeds/render.py with allowlisted markdownify input, mention suppression and missing metadata handling.
- [X] T020 [US1] Implement write-free preview and transactional creation in zerver/actions/channel_feeds.py with current posting checks, on-demand realm Feed Bot provisioning, private subscription, creation audit and on-commit scheduling. Reject internal requests until US4.
- [X] T021 [US1] Register preview and creation POST handlers in zproject/urls.py and zerver/views/channel_feeds.py with safe serialization and draft validation.
- [X] T022 [US1] Schedule staggered minute dispatch in zerver/management/commands/dispatch_channel_feeds.py and puppet/zulip/files/cron.d/channel-feeds, deploy the cron file via puppet/zulip/manifests/cron.pp and implement skip-locked claims and enqueue recovery.
- [X] T023 [US1] Register bounded dedicated consumers in zerver/worker/queue_processors.py and zerver/worker/channel_feeds.py, fetch outside locks and recheck claims, revision, approval, availability and bot rights under lock before committing.
- [X] T024 [US1] Implement model transitions 3–4 in zerver/lib/channel_feeds/delivery.py for initial and later batches, overflow, atomic history and sends via check_send_stream_message_by_id without link previews, 304 recovery and separate failure accounting after rollback. Add notice delivery in US3.
- [X] T025 [US1] Wire organization permission and setup panels, visible destinations and preselected menu entry in web/src/settings.ts, web/src/stream_popover.ts, web/src/channel_feed_form.ts and web/templates/channel_feed_form.hbs with all draft controls, inert diagnostics and prospective messages.
- [X] T026 [US1] Style setup in web/styles/channel_feeds.css and document setup and preview in starlight_help/src/content/docs/channel-feeds.md following docs/documentation/helpcenter.md.

**Checkpoint** — Verify the independent test and quickstart incoming scenarios before expanding delivery.

## Phase 4: User Story 2 - Follow a view outside Zulip (P1)

**Goal** — Read authorized views without a session. **Independent test** — Compare two users’ mentions, move a topic, revoke access and reset personal links. Expect empty authorized results then 404, while public links work until privacy changes.

### Tests

- [X] T027 [P] [US2] Test links, reset and sessionless GET contracts across formats, guests, searches, flags, DMs, moves, inactive users, malformed parameters and public privacy transitions in zerver/tests/test_channel_feed_readers.py.
- [X] T028 [P] [US2] Test cache isolation, edits, deletion, stale ETags and concurrent revocation including server disablement in zerver/tests/test_channel_feed_cache.py.
- [ ] T029 [P] [US2] Check view path round trips, public eligibility and bearer and reset warnings in web/tests/feed_links.test.cjs.

### Implementation

- [X] T030 [US2] Add bindings, lookup indexes and reset state in zerver/models/channel_feeds.py, zerver/models/users.py and zerver/migrations/0823_personal_feed_views.py per data-model.md `PersonalFeedView.Opaque ID`, `PersonalFeedView.realm`, `PersonalFeedView.owner`, `PersonalFeedView.immutable path digest`, `PersonalFeedView.normalized narrow JSON with stable channel/user IDs`, `PersonalFeedView.indexed channel and topic lookup for moves`, `PersonalFeedView.revision` and `UserProfile.revocation generation`. Renumber the migration against the current leaf if US1 has not landed.
- [X] T031 [US2] Map web/src/hash_parser.ts and web/src/hash_util.ts paths to validated current-principal narrows in zerver/lib/channel_feeds/reader_views.py using zerver/lib/narrow.py and spectator checks. Preserve empty results without broadening operands.
- [X] T032 [US2] Reuse equivalent bindings, sign all contract components with independent Django salt, atomically reset and audit in zerver/actions/feed_links.py. Update whole-topic bindings transactionally in zerver/actions/message_edit.py while preserving partial moves.
- [X] T033 [US2] Batch-load newest matches and serialize contract metadata, stable IDs and HTML for Atom and JSON Feed in zerver/lib/channel_feeds/serialize.py.
- [X] T034 [US2] Implement representation keys, five-minute maximum reuse, private revalidation and final authorization, generation and revision checks before 200 or 304 in zerver/lib/channel_feeds/reader_cache.py.
- [X] T035 [US2] Route links and reset POSTs and sessionless GET in zproject/urls.py and zerver/views/feed_links.py. Ignore cookies, reject malformed personal parameters without fallback and restrict unsigned reads to current web-public channels and topics.
- [X] T036 [US2] Add copy controls to every message view in web/src/feed_links.ts and web/templates/feed_links.hbs, integrate personal reset via web/src/settings.ts and document formats, sharing and revocation in starlight_help/src/content/docs/feed-links.md.

**Checkpoint** — Compare both formats with the newest 50 visible messages and repeat conditional requests after access changes.

## Phase 5: User Story 3 - Maintain a shared feed (P1)

**Goal** — Maintain delivery independently of creator membership. **Independent test** — Deactivate the creator, repair and resume as a subscriber, verify retained history and watch one third-failure notice change at seven days.

### Tests

- [X] T037 [P] [US3] Cover list, PATCH, DELETE and event contracts, stale revisions, redaction, creator departure, moves, archive, reassignment and pending work cancellation in zerver/tests/test_channel_feed_management.py.
- [X] T038 [P] [US3] Exercise notice limits, forbidden sends, retries, automatic pause and recovery with a controlled clock in zerver/tests/test_channel_feed_health.py.
- [ ] T039 [P] [US3] Test filtered lists, access loss, reconnect and partial edits in web/tests/channel_feeds.test.cjs.

### Implementation

- [X] T040 [US3] Implement manager checks and filtered, redacted list results in zerver/lib/channel_feeds/access.py and revision-checked actions in zerver/actions/channel_feeds.py. Preserve omitted fields and history, invalidate claims and changed validators, require fresh protected replacements, subscribe the bot on moves and audit changes and deletion.
- [X] T041 [US3] Connect archive, restore, deletion and reassignment to scheduling in zerver/actions/streams.py and zerver/lib/channel_feeds/delivery.py, keeping manual pause independent and blocking missing destinations.
- [X] T042 [US3] Implement FR-011 notice creation, retry, safe truncation, in-place update, pause and streak resets in zerver/lib/channel_feeds/health.py and zerver/lib/channel_feeds/delivery.py.
- [X] T043 [US3] Expose list, edit and delete in zproject/urls.py and zerver/views/channel_feeds.py. Define targeted post-commit events in zerver/lib/event_schema.py and zerver/lib/channel_feeds/events.py and recompute recipients on moves, subscription and role changes in zerver/actions/streams.py and zerver/actions/users.py.
- [X] T044 [US3] Wire channel menu and settings tabs, organization filtering, all FR-013 fields, permitted actions and reconnect refresh in web/src/stream_popover.ts, web/src/stream_settings_ui.ts, web/src/channel_feeds.ts, web/src/server_events_dispatch.js and web/templates/channel_feeds.hbs.
- [X] T045 [US3] Extend web/src/channel_feed_form.ts for partial changes, stale state and credential replacement and document management and failure recovery in starlight_help/src/content/docs/channel-feeds.md.

**Checkpoint** — Verify two live sessions lose and gain the correct entries on a private move.

## Phase 6: User Story 4 - Connect an internal source (P1)

**Goal** — Allow approved internal endpoints within operator policy. **Independent test** — Compare member and admin Jenkins previews, deliver in the approved realm only, then change host and audience and verify suspension pending approval.

### Tests

- [X] T046 [P] [US4] Cover preview, create, PATCH and worker authorization across realms, redirects, changed endpoint, expanded audience and credential isolation in zerver/tests/test_internal_channel_feeds.py.
- [ ] T047 [P] [US4] Test admin retry, editing and building icon in web/tests/internal_channel_feeds.test.cjs.

### Implementation

- [X] T048 [US4] Implement isolated realm routing in zerver/lib/channel_feeds/egress.py and zerver/lib/channel_feeds/fetch.py with connection-time checks at each hop, infrastructure exclusions and default denial without operator configuration.
- [X] T049 [US4] Enforce owner/admin designation and renewed approval in zerver/views/channel_feeds.py and zerver/actions/channel_feeds.py, audit changes, suspend on privacy expansion in zerver/actions/streams.py and revalidate before fetch and send in zerver/worker/channel_feeds.py.
- [X] T050 [US4] Add authorized network retry after reachability failure and edit approval in web/src/channel_feed_form.ts, show the building icon in web/templates/channel_feeds.hbs and explain operator prerequisites in starlight_help/src/content/docs/channel-feeds.md.

**Checkpoint** — Confirm ordinary fetches remain public-only and no saved login crosses origins.

## Phase 7: User Story 5 - Consolidate subscriptions (P2, GA)

**Goal** — Transfer portable settings without granting access. **Independent test** — Import exported and nested reader lists in another realm, checking unique matches, fallback, invalid rows, paused entries and member denial.

### Tests

- [X] T051 [P] [US5] Test export and import contracts, dry-run parity, bounded XML, secret omissions, ambiguous matches, fresh approvals and first activation in zerver/tests/test_channel_feed_opml.py.
- [X] T052 [P] [US5] Test transfer visibility, fallback selection and per-row feedback in web/tests/channel_feed_opml.test.cjs.

### Implementation

- [X] T053 [US5] Implement transient conversion and bounded entity-free nested parsing in zerver/lib/channel_feeds/opml.py per data-model.md `TransferEntry.Transient outline position`, `TransferEntry.name`, `TransferEntry.safe URL or missing marker`, `TransferEntry.auth kind`, `TransferEntry.channel name`, `TransferEntry.template`, `TransferEntry.interval`, `TransferEntry.internal review flag` and `TransferEntry.validation result`.
- [X] T054 [US5] Serialize safe OPML 2.0 and namespaced settings in zerver/lib/channel_feeds/opml.py. Implement reader defaults, unique matching, authorized fallback, dry run and commit-time revalidation through shared creation actions in zerver/actions/channel_feed_import.py. Keep incomplete and internal entries paused until repaired and approved.
- [X] T055 [US5] Route admin-only filtered export and import POSTs with per-outline outcomes in zproject/urls.py and zerver/views/channel_feeds.py.
- [X] T056 [US5] Add organization transfer controls, review and explicit commit in web/src/channel_feed_opml.ts and web/templates/channel_feed_opml.hbs and document migration in starlight_help/src/content/docs/channel-feeds.md.

**Checkpoint** — Compare web and API outcomes and inspect exports for synthetic credentials.

## Phase 8: Polish & Cross-Cutting Concerns

Run applicable checks before each release, repeating them for GA.

- [X] T057 [P] Add realm counts, daily posts, reader requests and hits, failure causes and queue lag in analytics/lib/counts.py and zerver/lib/channel_feeds/metrics.py with worker and reader instrumentation and no sensitive labels.
- [X] T058 [P] Detect active zulip_rss identity and recorded client activity in zerver/lib/events.py and expose one-click setup from RSS integration help via web/src/channel_feed_form.ts and a new RSS help entry registered in zerver/lib/integrations.py with templates/zerver/integrations/rss.html without importing bot configuration.
- [X] T059 [P] Document deployment, schema and security review, isolated routing, queue sizing, key backup and MultiFernet rotation, switch-first rollback and staged dates in docs/subsystems/channel-feeds.md.
- [ ] T060 Exercise complete browser flows in web/e2e-tests/channel-feeds.test.ts and follow .claude/rules/ui-testing.md and the visual-test skill for narrow screens, themes, translations and keyboard navigation.
- [ ] T061 Run backend modules from T003–T051, Node, OpenAPI checks and lint per specs/001-channel-feeds/quickstart.md. Verify migrations on fresh and upgraded realms, API review, switch rollback, secret absence, zero duplicates and visibility across all scenarios.
- [ ] T062 Run the ten timed trials and cold and warm 300-feed/300-reader comparison in specs/001-channel-feeds/quickstart.md against SC-002–004. Record results and the GA+90 adoption and support baseline comparison procedure in docs/subsystems/channel-feeds.md.

## Dependencies & Execution Order

Setup → foundation → {US1, US2}. US1 → US3 → US4 → US5. US2 joins US1, US3 and US4 for the March release. US5 requires management and internal approval but no reader functionality. Apply Phase 8 to each release scope.

Start each story with its independent test group, then proceed in listed order except for marked parallel groups. Coordinate migration numbers, shared routes, registration and changelog edits sequentially across branches. Model tasks and the behavior they support should land together where necessary to keep commits passing.

## Parallel examples by user story

| Story | Concurrent work |
| --- | --- |
| US1 | T006–T009 in separate suites, then T015–T017 after schema work |
| US2 | T027 reader contract, T028 cache and T029 client |
| US3 | T037 management, T038 health and T039 client |
| US4 | T046 routing and T047 controls |
| US5 | T051 transfer contract and T052 review UI |

## Implementation Strategy

Validate setup, foundation and US1 as the ordinary-source MVP. Develop US2 independently while extending US1 with US3 and US4. Demonstrate ready increments at partner review on January 26, 2027. Gate March 29 Cloud and Server 12.0-beta1 on all P1 checkpoints and applicable release checks. Add US5 for June 7 GA and evaluate SC-001 after 90 days.


## Implementation verification

The client shares one channel feeds module and one Node template suite across
the five stories. Reader bindings and feed tables share migration 0822.
The browser suite exercises personal link creation, narrow layout, keyboard
dismissal, integration setup, destination selection, pause and deletion.
The transport fixture runs a local HTTP proxy for both routes and rejects
an unconfigured second realm. It does not validate a deployed proxy's DNS
policy. Delivery tests exercise competing claim attempts and replay in
sequence, without simultaneous database connections.

Remaining verification includes live permission loss and reconnect, internal
retry and editing in the browser, the complete visual matrix, independent
participant trials and production-like load. See the measurements and
release criteria in docs/subsystems/channel-feeds.md. The cold simulation
exceeded the ordinary-send latency budget.
