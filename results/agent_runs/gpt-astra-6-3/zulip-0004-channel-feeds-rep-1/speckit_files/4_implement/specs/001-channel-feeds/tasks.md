---
description: "Implementation tasks for Channel Feeds"
---

# Tasks: Channel Feeds

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

## Format and paths

Paths start at the repository root. Model citations resolve relative to this document. [P] marks independent work within a ready group. Each story starts with checks for its specified acceptance scenarios. Use mocked network responses, synthetic secrets and a controlled clock.

## Phase 1: Setup

- [ ] T001 [P] Prepare the disposable two-realm environment and controlled source endpoints from specs/001-channel-feeds/quickstart.md with PostgreSQL, cache, RabbitMQ and HTTPS.
- [X] T002 [P] Create the shared package in zerver/lib/channel_feeds/__init__.py and reusable role, channel, clock and response fixtures in zerver/tests/channel_feed_fixtures.py.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Implement the server override and Cloud Standard/Plus and self-hosted defaults in zproject/default_settings.py and zerver/lib/channel_feeds/availability.py. Cover the plan matrix in zerver/tests/test_feed_availability.py.
- [X] T004 [P] Provision independent encryption and digest keys in scripts/setup/generate_secrets.py and implement contextual AES-GCM, missing-key rejection and rotation in zerver/lib/channel_feeds/secrets.py and zerver/management/commands/rotate_feed_keys.py per data-model.md ChannelFeed.address, ChannelFeed.validators, ChannelFeed.auth and SeenItem.digest.
- [X] T005 [P] Define minimal audit events in zerver/models/realm_audit_logs.py and transaction helpers in zerver/lib/channel_feeds/audit.py per data-model.md RealmAuditLog.actor, RealmAuditLog.subject_id, RealmAuditLog.timestamp, RealmAuditLog.operation and RealmAuditLog.changed_field_names.
- [ ] T006 Install shared sensitive request and error filtering in zerver/lib/channel_feeds/redaction.py and puppet/zulip/templates/nginx.conf.template.erb. Cover application logs, proxy paths, traces, exception details and uploaded bodies with marker checks in zerver/tests/test_feed_privacy.py.
- [X] T007 Publish availability through zerver/lib/events.py and web/src/page_params.ts with live changes via zerver/lib/event_types.py. Gate web entry points and clear disabled state in web/src/channel_feeds.ts. Verify in zerver/tests/test_events.py.

**Checkpoint** Both branches can use the same availability, privacy, audit and key services. Install keys before protected writes.

## Phase 3: User Story 1 - Bring updates into a topic (P1, MVP)

**Goal** Preview and deliver ordinary feeds independently of the creator.
**Independent test** Preview five private-channel entries without writes, save for three posts and five seen rows, reorder and add one for one post. Denied requests make zero connections.

### Acceptance checks

- [ ] T008 [P] [US1] Cover group settings, list, preview, create and event contracts in zerver/tests/test_channel_feeds.py including inaccessible channels, denied requests, defaults and preview side effects.
- [X] T009 [P] [US1] Exercise all formats, ordering, empty and short feeds, duplicate and absent identities, dangerous markup, transport bounds and redirects in zerver/tests/test_feed_sources.py.
- [ ] T010 [P] [US1] Simulate first and later batches, twelve new items, concurrent claims, lease expiry, rollback, missing send IDs, retries, separate subscriptions and disablement in zerver/tests/test_feed_delivery.py.
- [ ] T011 [P] [US1] Cover both add paths, picker visibility, safe errors, group controls and live additions in web/tests/channel_feeds.test.cjs and web/e2e-tests/channel_feeds.ts.

### Implementation

- [X] T012 [US1] Register the group setting in zerver/models/realms.py and zerver/actions/create_realm.py with staged migrations in zerver/migrations/ per data-model.md Realm.can_create_feeds_group. Validate administrator and owner changes in zerver/views/realm.py.
- [X] T013 [US1] Define subscription, managed bot binding and history tables in zerver/models/channel_feeds.py, register in zerver/models/__init__.py and generate indexed migrations in zerver/migrations/. Follow data-model.md ChannelFeed.id, ChannelFeed.realm, ChannelFeed.destination, ChannelFeed.creator, ChannelFeed.created_time, ChannelFeed.name, ChannelFeed.topic_template, ChannelFeed.interval, ChannelFeed.revision, ChannelFeed.host, ChannelFeed.public_address, ChannelFeed.auth, ChannelFeed.setup_requirements, ChannelFeed.company_approval, ChannelFeed.address, ChannelFeed.validators, ChannelFeed.initialized, ChannelFeed.pause_reason, ChannelFeed.next_due, ChannelFeed.lease_token, ChannelFeed.lease_expiry, ChannelFeed.last_attempt, ChannelFeed.last_result, ChannelFeed.last_success, ChannelFeed.consecutive_failures, ChannelFeed.first_failure_time, ChannelFeed.notice, SeenItem.feed, SeenItem.digest, SeenItem.first_seen and SeenItem.delivered. Exclude protected rows from zerver/lib/export.py.
- [ ] T014 [P] [US1] Wrap OutgoingSession in zerver/lib/channel_feeds/transport.py with connection-time public policy, no ambient state or retries, ten-second total deadline, 2 MB wire and decoded limits, five validated redirects, source-bound validators and protected 301/308 updates.
- [X] T015 [P] [US1] Normalize RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 in zerver/lib/channel_feeds/parsing.py with bounded defusedxml and JSON, stable date ordering, GUID/ID then link identity, skip counts and deduplication before limits.
- [X] T016 [P] [US1] Render safe linked or plain bold titles, optional italic author and UTC date, mention-safe Markdown and link-preserving 1,000-character summaries in zerver/lib/channel_feeds/formatting.py. Apply data-model.md ChannelFeed.name and ChannelFeed.topic_template during expansion.
- [X] T017 [US1] Combine fetching and rendering in zerver/lib/channel_feeds/sources.py for preview and delivery. Distinguish connection failures from status and parse errors, cap safe excerpts at 2,000 characters and suppress uncertain links and reflected secrets.
- [X] T018 [US1] Lock first-use Feed Bot provisioning and private memberships in zerver/actions/channel_feeds.py. Reserve the realm identity, restrict interactive use, authorize before network access, validate visible destinations, resolve independent title defaults, protect token URLs and audit saves including paused creation.
- [X] T019 [US1] Implement 15-second skip-locked scans, staggered schedules, expiring claims and post-commit ID/revision/token dispatch in zerver/management/commands/check_channel_feeds.py and zerver/lib/queue.py. Supervise scheduler and consumer in puppet/zulip/templates/supervisor/zulip.conf.template.erb.
- [X] T020 [US1] Fetch outside locks in zerver/worker/channel_feeds.py then recheck realm, availability, lease, revision and destination under lock in zerver/actions/channel_feeds.py. Bulk compare history, send three initially or ten plus overflow in the fallback topic, commit all seen rows, messages, validators and scheduling together and record failures separately after rollback.
- [X] T021 [US1] Route filtered GET, preview and create in zproject/urls.py and zerver/views/channel_feeds.py using contracts/interfaces.md. Emit scoped post-commit channel_feed invalidations and register group changes in zerver/lib/event_types.py and zerver/lib/events.py.
- [ ] T022 [US1] Document and exercise creation, lists, group PATCH, bootstrap and events in zerver/openapi/zulip.yaml and zerver/tests/test_channel_feeds.py with examples, Changes notes and tools/create-api-changelog entries in api_docs/unmerged.d/.
- [X] T023 [US1] Build localized channel menu, Feeds panel and organization settings with channel filter, creation group control, safe summaries and shared preview/save form in web/src/stream_popover.ts, web/src/stream_settings_ui.ts, web/src/channel_feeds.ts, web/templates/channel_feeds.hbs and web/styles/channel_feeds.css. Refetch on events, reconnect and permission or subscription changes.
- [X] T024 [US1] Detect active zulip_rss usage in zerver/lib/integrations.py and open prefilled setup from templates/zerver/integrations/doc.html via web/src/channel_feeds.ts. Flag missing values and explain stopping the script before delivery in starlight_help/src/content/docs/channel-feeds.md.

## Phase 4: User Story 2 - Follow a Zulip view elsewhere (P1)

**Goal** Let guests and members follow current authorized views in signed-out readers.
**Independent test** Compare two users’ mentions and a moved topic in both formats. Verify corrections, empty results after lost personal access, public denial after privatization and permanent rejection of reset links.

### Acceptance checks

- [ ] T025 [P] [US2] Test issuance, reset and reader contracts in zerver/tests/test_feed_links.py across all view types, guests, altered and wrong-realm URLs, session independence, public restrictions, disablement and bulk deactivation followed by reactivation.
- [ ] T026 [P] [US2] Check newest 50, edits, deletion, renamed and archived targets, concurrent issuance, full, partial and chained moves, visibility changes on warm cache and conditional responses in zerver/tests/test_feed_link_results.py.
- [ ] T027 [P] [US2] Exercise copy, public eligibility, confidentiality and reset warnings in web/tests/feed_links.test.cjs and web/e2e-tests/feed_links.ts.

### Implementation

- [X] T028 [US2] Add indexed link storage and migrations in zerver/models/channel_feeds.py, zerver/models/users.py and zerver/migrations/ per data-model.md UserProfile.feed_link_generation, ViewLink.id, ViewLink.realm, ViewLink.owner, ViewLink.scope, ViewLink.generation, ViewLink.original_path, ViewLink.parsed_terms, ViewLink.stream_ids, ViewLink.topic_target and ViewLink.dm_participants. Exclude links from zerver/lib/export.py.
- [X] T029 [US2] Validate accessible paths including home, searches, flags and DMs via zerver/lib/url_decoding.py in zerver/actions/feed_links.py. Resolve stable operands, protect terms, sign the contract tuple with dedicated salt, restrict public issuance and audit atomic personal resets. Increment generations on all deactivation paths in zerver/actions/users.py.
- [X] T030 [US2] Coordinate issuance and moves using consistent locks in zerver/actions/message_edit.py and zerver/actions/feed_links.py. Check remaining source messages before retargeting explicit topics and preserve signature input and original public scope.
- [X] T031 [US2] Resolve owner or spectator and select current matches in a consistent snapshot via normal fetch_messages and history checks in zerver/lib/channel_feeds/readers.py. Apply contract empty versus 404 semantics independently of browser sessions.
- [X] T032 [US2] Serialize Atom and JSON Feed 1.1 with contract fields and stable IDs in zerver/lib/channel_feeds/serialization.py. Cache for at most five minutes by realm, format, equivalent authority, presentation, effective view, ordered IDs and rendered-field digest. Keep private terms and bearer URLs out.
- [X] T033 [US2] Route issuance, reset and HTTPS readers in zproject/urls.py and zerver/views/feed_links.py. Set MIME types, private no-cache and opaque ETags. Recheck authority, generation, availability and current results before reuse or 304.
- [X] T034 [US2] Document link and reset operations, access outcomes, suffixes and conditional requests in zerver/openapi/zulip.yaml and api_docs/feed-links.md with tested examples, Changes notes and generated entries in api_docs/unmerged.d/.
- [X] T035 [US2] Add localized Copy feed link across views, personal default, eligible scope choice and warnings in web/src/message_view_header.ts and web/src/feed_links.ts. Wire Personal settings → Feeds reset in web/src/settings_account.ts and web/templates/feed_links.hbs. Explain confidential links in starlight_help/src/content/docs/feed-links.md.

## Phase 5: User Story 3 - Keep a shared feed running (P1)

**Goal** Maintain subscriptions safely through staff, destination and health changes.
**Independent test** Deactivate the creator, verify delivery, change hosts while paused as a subscriber and resume without replay. Advance from three failures to seven days and verify one edited notice.

### Acceptance checks

- [ ] T036 [P] [US3] Test managed_only, PATCH and DELETE contracts in zerver/tests/test_channel_feeds.py for all roles, lost membership, retained attribution, hidden destinations, omitted fields, moving, archival, restoration and deletion during fetch.
- [ ] T037 [P] [US3] Exercise failure timing, deleted notices, 304 recovery, resume, stale jobs and retained seen history after message deletion or source edits in zerver/tests/test_feed_delivery.py.
- [ ] T038 [P] [US3] Verify permitted controls and both audiences’ panel updates across two browsers in web/e2e-tests/channel_feeds.ts.

### Implementation

- [X] T039 [US3] Lock and reauthorize each maintenance action in zerver/actions/channel_feeds.py. Apply data-model.md ChannelFeed.revision, ChannelFeed.pause_reason, ChannelFeed.next_due and ChannelFeed.validators transitions, clean unused bot memberships, preserve history across moves, destroy secrets on deletion and audit changed fields.
- [X] T040 [US3] Integrate archival suspension and restoration in zerver/management/commands/check_channel_feeds.py and zerver/worker/channel_feeds.py. Implement guarded health transitions in zerver/actions/channel_feeds.py per data-model.md ChannelFeed.consecutive_failures, ChannelFeed.first_failure_time and ChannelFeed.notice with Feed Bot and 500 safe excerpt characters.
- [X] T041 [US3] Expose redacted maintenance lists, partial edits and deletion in zerver/views/channel_feeds.py and zproject/urls.py. Invalidate old and new destinations separately after commit in zerver/lib/events.py.
- [X] T042 [US3] Add maintenance schemas, examples and Changes notes in zerver/openapi/zulip.yaml and generate corresponding entries in api_docs/unmerged.d/.
- [X] T043 [US3] Implement edit, move, pause, resume and delete in web/src/channel_feeds.ts and web/templates/channel_feeds.hbs with current health, creator and permission-aware actions. Explain recovery and retention in starlight_help/src/content/docs/channel-feeds.md.

## Phase 6: User Story 4 - Connect a company source (P1)

**Goal** Support authenticated sources and operator-limited company access.
**Independent test** Compare ordinary and approved previews, save and deliver, edit only the interval, then change origin. Verify credentials persist only on the first edit and approval never transfers.

### Acceptance checks

- [ ] T044 [P] [US4] Test Basic, header, company preview and edit contracts for each role, absent keys, denied destinations, redirects and staged replacements in zerver/tests/test_feed_company.py.
- [ ] T045 [P] [US4] Check synthetic markers across storage, diagnostics, events, audit, exports, logs, messages and forms in zerver/tests/test_feed_privacy.py and web/tests/channel_feeds.test.cjs.

### Implementation

- [X] T046 [US4] Enforce operator-defined company policy at connection time in zproject/default_settings.py and zerver/lib/channel_feeds/transport.py. Deny absent policy, revalidate every hop, stop before unapproved changes and strip origin-bound headers and validators.
- [X] T047 [US4] Implement tagged auth validation, forbidden header checks, explicit replacement and clearing, origin comparisons and administrator or owner approval in zerver/actions/channel_feeds.py per data-model.md ChannelFeed.auth, ChannelFeed.company_approval and ChannelFeed.pause_reason. Audit transitions and stage subscriber changes without fetching.
- [X] T048 [US4] Apply identical protected settings to saved preview overrides, save and worker checks in zerver/views/channel_feeds.py and zerver/lib/channel_feeds/sources.py. Return only safe methods and status. Document client rules and examples in zerver/openapi/zulip.yaml with Changes notes and generated entries in api_docs/unmerged.d/.
- [X] T049 [US4] Add localized write-only controls, explicit replace/clear, administrator retry after failure, pending approval and accessible building icon in web/src/channel_feeds.ts and web/templates/channel_feeds.hbs. Document operator limits and approvals in starlight_help/src/content/docs/channel-feeds.md.

## Phase 7: User Story 5 - Consolidate organizations (P2, GA)

**Goal** Transfer subscriptions without carrying private settings or company grants.
**Independent test** Transfer matching, unmatched and authenticated entries between realms. Require fallback before writes, import valid siblings and keep incomplete entries paused until replacement and explicit resume.

### Acceptance checks

- [ ] T050 [P] [US5] Test both OPML contracts in zerver/tests/test_feed_opml.py with role and creation checks, nested reader files, malformed documents, invalid siblings, dry runs, changed permissions, confidential URLs and forged grants.
- [ ] T051 [P] [US5] Verify fallback, indexed errors and setup prompts through completion in web/e2e-tests/feed_opml.ts.

### Implementation

- [X] T052 [US5] Enforce conservative public-address eligibility in zerver/actions/channel_feeds.py before export. Implement bounded, fetch-free OPML parsing and portable OPML 2.0 serialization in zerver/lib/channel_feeds/opml.py using contract attributes and data-model.md TransferOutline.index, TransferOutline.display_fields, TransferOutline.public_address, TransferOutline.auth_mode, TransferOutline.missing_fields and TransferOutline.resolved_channel. Ignore supplied credentials and approvals.
- [X] T053 [US5] Match visible names, validate fallback before writes, apply creation defaults and revalidate each commit in zerver/actions/channel_feeds.py. Use audited creation, pause incomplete records and discard uploads after processing.
- [X] T054 [US5] Route owner and administrator attachment export, dry run and import in zproject/urls.py and zerver/views/channel_feeds.py. Return indexed outcomes and IDs. Add tested examples and Changes notes in zerver/openapi/zulip.yaml and generated entries in api_docs/unmerged.d/.
- [X] T055 [US5] Add explicit public-address designation in web/src/channel_feeds.ts. Provide export, preview, fallback, commit and setup controls in web/templates/channel_feeds.hbs and web/src/channel_feeds.ts. Document migration in starlight_help/src/content/docs/channel-feeds.md.

## Phase 8: Polish & cross-cutting concerns

Run beta checks after US1–US4, then repeat applicable checks with US5 for GA.

- [X] T056 [P] Add realm snapshots and daily delivery, bounded failure, request and serialization-hit counts in analytics/lib/counts.py, zerver/worker/channel_feeds.py and zerver/views/feed_links.py. Separate 304s from reuse and reconcile fixture totals in analytics/tests/test_counts.py.
- [ ] T057 [P] Document installation, key backup and rotation, egress, supervision, disablement, draining and recovery in docs/production/channel-feeds.md. Rehearse rollback with queued jobs and warm links per specs/001-channel-feeds/quickstart.md.
- [ ] T058 [P] Review localized UI with .claude/skills/visual-test/SKILL.md and .claude/rules/ui-testing.md across keyboard, screen reader labels, narrow screens, dark mode and translation. Run the nine-of-ten three-minute setup and pause study in specs/001-channel-feeds/quickstart.md.
- [ ] T059 Run the one-hour paired workload in specs/001-channel-feeds/quickstart.md with 300 subscriptions and 300 readers. Record at least 95% healthy starts within 60 seconds and at most 5% message-view p95 regression as gates. Review load, migrations, keys and egress at the January 26, 2027 checkpoint.
- [ ] T060 Run stage-appropriate backend, API, Node, Puppeteer and lint commands from specs/001-channel-feeds/quickstart.md. Verify SC-06 across scenarios and check API double entries and help coverage before March 29 beta and June 7 GA.
- [ ] T061 At GA plus 90 days evaluate SC-01–03 using specs/001-channel-feeds/quickstart.md and analytics/lib/counts.py. Report eligible Cloud adoption, equal-window ticket decline and reusable results divided by all reader requests against 25%, 70% and strictly over 90% respectively.

## Dependencies & execution order

Setup → foundations → {US1, US2}. US1 → US3 → US4. US2 and US4 → beta checks → beta. US4 → US5 → GA checks → GA → T061. US5 can proceed alongside beta validation in isolation. T059 follows T056. T060 closes each release gate after the applicable reviews.

Within stories, establish acceptance checks first, then storage, actions, routes and UI. Keep tests and API documentation in the corresponding implementation commits. Serialize edits to shared model registries, migrations, routes, event definitions and OpenAPI even across independent branches.

## Parallel examples by story

| Story | Independent work |
| --- | --- |
| US1 | T008–T011 cover separate suites. After T013, run T014–T016 together. |
| US2 | T025–T027 split authorization, results and web checks. |
| US3 | T036–T038 split maintenance, delivery and browser checks. |
| US4 | T044 and T045 separate policy behavior from disclosure checks. |
| US5 | T050 and T051 cover server transfer and browser setup independently. |

## Implementation strategy

Demonstrate US1 alone in a disposable realm as the MVP. Develop US2 alongside inbound work. Extend the same subscription actions through US3 and US4 before releasing inbound and outbound support together. Add transfer at GA. Keep deferred features outside these increments.

## Implementation verification

Local verification used disposable Zulip test databases, mocked source responses and the development browser environment. Public fetches require a policy-enforcing proxy. Company fetches require a separate configured proxy. Compressed responses are rejected. These choices keep unconfigured installations from falling back to direct network access.

The focused backend, API, Node and channel feeds Puppeteer runs passed. Desktop and narrow screenshots were reviewed. Django system checks, migration drift checks and TypeScript compilation passed. The checkout has no upstream/main reference for gitlint.

Unchecked tasks retain their original acceptance criteria. Remaining work includes controlled HTTPS and deadline tests, the full role, concurrency, privacy and two-browser matrices, OPML browser coverage, rollback rehearsal, participant testing, the paired one-hour workload and scheduled release and adoption measurements. Local tests provide no production adoption data.
