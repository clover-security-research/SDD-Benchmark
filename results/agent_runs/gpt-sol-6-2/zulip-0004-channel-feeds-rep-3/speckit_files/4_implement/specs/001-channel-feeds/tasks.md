---
description: "Implementation tasks for Channel Feeds"
---

# Tasks: Channel Feeds

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [web and reader contract](contracts/web-and-reader.md), and [validation guide](quickstart.md).

**Conventions** — Paths are repository-relative unless they refer to feature design documents. [P] marks work that can proceed alongside the paired tasks listed below. Schema identifiers in task citations spell the prose entities in PascalCase: ChannelFeedSubscription, SeenFeedItem, FeedLink, TopicReference, RenderedCacheEntry, and FeedTransferEntry. The rollout checkpoint for US1 is an implementation milestone. Beta delivery includes US1–US4.

## Phase 1 — Setup

- [X] T001 Prepare the provisioned environment and controlled source, timing, persona, channel, key-storage and entitlement fixtures described in `specs/001-channel-feeds/quickstart.md`, using `tools/provision` and `tools/run-dev`.

## Phase 2 — Foundational

- [X] T002 Implement shared availability policy in `zerver/lib/feed_availability.py`, settings in `zproject/default_settings.py` and `zproject/prod_settings_template.py`, and capability discovery in `zerver/lib/events.py`. Apply operator default-on, self-hosted and explicit Cloud entitlement rules and a separate GA transfer gate. Expose protected-write availability. Wire the gate into REST, reader and worker entry points as they land.
- [X] T003 Add shared inbound models and additive migrations in `zerver/models/channel_feeds.py`, `zerver/models/__init__.py` and `zerver/migrations/`. Apply [data-model.md](data-model.md) definitions for `ChannelFeedSubscription.id`, `ChannelFeedSubscription.realm`, `ChannelFeedSubscription.channel`, `ChannelFeedSubscription.creator`, `ChannelFeedSubscription.topic_template`, `ChannelFeedSubscription.name`, `ChannelFeedSubscription.source_host`, `ChannelFeedSubscription.safe_address`, `ChannelFeedSubscription.protected_source_settings`, `ChannelFeedSubscription.auth_method`, `ChannelFeedSubscription.company_network`, `ChannelFeedSubscription.interval_minutes`, `ChannelFeedSubscription.paused`, `ChannelFeedSubscription.next_fetch_at`, `ChannelFeedSubscription.generation`, `ChannelFeedSubscription.lease_token`, `ChannelFeedSubscription.lease_expires_at`, `ChannelFeedSubscription.validators`, `ChannelFeedSubscription.last_fetch_status`, `ChannelFeedSubscription.failure_count`, `ChannelFeedSubscription.first_failure_at`, `ChannelFeedSubscription.notice_message_id`, `SeenFeedItem.subscription`, `SeenFeedItem.canonical_identity`, `SeenFeedItem.first_seen_at` and `SeenFeedItem.sent_message`. Index active due work and preserve deduplication when a sent message is deleted.
- [X] T004 Implement shared inbound settings validation, versioned authenticated encryption and safe projections in `zerver/lib/channel_feed_settings.py`. Implement the resulting-configuration rules for `ChannelFeedSubscription.protected_source_settings`, `ChannelFeedSubscription.auth_method`, `ChannelFeedSubscription.validators`, `ChannelFeedSubscription.topic_template` and `ChannelFeedSubscription.safe_address` in [data-model.md](data-model.md), and the write-only update rules and permitted headers in the API contract.
- [X] T005 Add idempotent per-realm Feed Bot provisioning and shared delivery eligibility in `zerver/actions/channel_feed_bot.py` using `zerver/actions/create_user.py` and `zerver/actions/streams.py`. Check destination access and private-channel subscription rules and keep organization-owned delivery independent of the creator.

## Phase 3 — User Story 1: Subscribe a topic to an external feed (P1)

**Goal** — Preview, save and poll an organization-owned feed.

**Independent test** — Preview a five-item source without posting, save and see the latest three, then deactivate the creator and deliver one new item within the poll interval plus one minute.

- [X] T006 [P] [US1] Write preview/create contract and delivery regressions in `zerver/tests/test_channel_feeds.py`, covering format fixtures, rendering, malformed responses, ignored identities, ordering, caps, validators, redirect outcomes, credential secrecy, overlapping jobs, rollback and creator deactivation.
- [X] T007 [P] [US1] Add editor entry point and preview/save browser scenarios in `web/e2e-tests/channel-feeds.test.ts`.
- [X] T008 [P] [US1] Implement bounded outbound fetch and safe diagnostics in `zerver/lib/channel_feed_fetch.py` using `zerver/lib/outgoing_http.py`. Enforce the contract's address and redirect policy at the connecting hop, total timeout and decoded size bounds, scope credentials, reject authenticated downgrades, and return accepted permanent redirects only after a successful fetch. Apply the [data-model.md](data-model.md) behavior of `ChannelFeedSubscription.validators`.
- [X] T009 [P] [US1] Parse and safely render supported RSS, Atom and JSON formats in `zerver/lib/channel_feed_items.py`. Apply `SeenFeedItem.canonical_identity` from [data-model.md](data-model.md), deterministic source ordering, title/topic defaults, placeholder expansion and FR-007 Markdown rendering without unintended mentions, previews or fetches.
- [X] T010 [US1] Implement stateless preview and initial transactional save in `zerver/actions/channel_feeds.py`. Recheck policy on save, post up to three items and record all observed identities. Record creation audits in `zerver/models/realm_audit_logs.py`.
- [X] T011 [US1] Implement bounded minute dispatch, queue processing and success finalization in `zerver/management/commands/dispatch_channel_feeds.py`, `puppet/zulip/templates/cron.template.erb`, `zerver/worker/queue_processors.py` and `zerver/actions/channel_feeds.py`. Fetch outside locks, recheck lease/generation and availability before finalizing, atomically persist seen items and sends, enforce burst limits, and track typed failure outcomes and aggregate delivery counts.
- [X] T012 [US1] Add Who can add feeds to `zerver/models/realms.py`, `zerver/migrations/` and `zerver/views/realm.py`, with the Members default and eligible group options from FR-002. Enforce it for new feed preview and save in `zerver/views/channel_feeds.py` and wire POST create/preview in `zproject/urls.py`.
- [X] T013 [US1] Build the shared creation editor in `web/src/channel_feed_editor.ts` and `web/templates/channel_feed_editor.hbs`, and connect the channel menu and organization UI in `web/src/stream_popover.ts` and `web/src/settings_org.ts`. Include the permission setting, accessible channels, defaults, auth inputs, placeholders and safe preview results.

## Phase 4 — User Story 2: Follow a Zulip view in a reader (P1)

**Goal** — Issue reader links from every supported view and enforce current visibility on each refresh.

**Independent test** — Open copied personal and public links without a session, compare results to the source views, then change access, move a topic and reset personal links.

- [X] T014 [P] [US2] Write issuance/reset and reader contract regressions in `zerver/tests/test_feed_links.py` for guest and public access, session independence, view coverage, continuity, format, cache isolation, ETags, deletion/edit revisions, deactivation and reset.
- [X] T015 [P] [US2] Write menu and reset coverage in `web/e2e-tests/feed-links.test.ts` for channel, topic, mentions, starred, direct/group and search views.
- [X] T016 [US2] Add link authority, durable locators and user generation in `zerver/models/feed_links.py`, `zerver/models/users.py`, `zerver/models/__init__.py` and `zerver/migrations/`. Apply [data-model.md](data-model.md) definitions for `FeedLink.token_digest`, `FeedLink.realm`, `FeedLink.format`, `FeedLink.canonical_narrow`, `FeedLink.scope`, `FeedLink.created_at`, `FeedLink.user_id`, `FeedLink.issued_generation`, `UserProfile.feed_link_generation`, `TopicReference.channel_id` and `TopicReference.normalized_topic`.
- [X] T017 [P] [US2] Implement full-topic rename/move/merge continuity and structured search operand updates in `zerver/actions/message_edit.py` and `zerver/actions/feed_topic_references.py`. Determine completeness across the entire topic and preserve original references on partial moves.
- [X] T018 [P] [US2] Implement issuance, canonical narrow validation, HTTPS realm links, generation revocation and reset auditing in `zerver/actions/feed_links.py`, `zerver/actions/users.py` and `zerver/models/realm_audit_logs.py`.
- [X] T019 [US2] Resolve the token and live authorized selection for reader requests in `zerver/views/feed_reader.py` using `zerver/views/message_fetch.py`. Enforce current personal or web-public authority before cache and conditional handling, including valid empty personal views and 404 cases.
- [X] T020 [US2] Serialize Atom and JSON Feed and implement reuse, coalescing and conditional responses in `zerver/lib/feed_reader.py`. Apply [data-model.md](data-model.md) definitions for `RenderedCacheEntry.key`, `RenderedCacheEntry.serialized_content`, `RenderedCacheEntry.etag` and `RenderedCacheEntry.lifetime` and enforce the reader contract's identities, ordering, item cap, revision and cache-control rules.
- [X] T021 [US2] Wire issuance/reset in `zerver/views/feed_links.py` and reader and REST routes in `zproject/urls.py`. Exclude bearer URLs from app logging in `zproject/settings.py` and deployment logging in `puppet/zulip/templates/nginx.conf.template.erb`, and count requests/reuse without token values.
- [X] T022 [US2] Add copy controls and format/scope choices in `web/src/feed_links.ts`, `web/src/stream_popover.ts`, `web/src/topic_popover.ts`, and `web/src/narrow_banner.ts`. Use canonical backend narrows. Add the reset control in `web/src/settings_account.ts`, `web/src/settings_sections.ts` and `web/templates/settings/feed_settings.hbs`.

## Phase 5 — User Story 3: Maintain a feed as a channel subscriber (P1)

**Goal** — Keep feeds discoverable and editable by authorized maintainers, with actionable health status.

**Independent test** — As a non-creator subscriber, pause, change to a source repeating an old ID and resume. Check deduplication, live list updates and the health notice through auto-pause.

- [X] T023 [P] [US3] Extend contract and lifecycle regressions in `zerver/tests/test_channel_feeds.py` for filtered list, existing-feed preview, update/delete, maintainer permissions, channel moves, stale work, failure streaks, notice deletion and audience isolation.
- [X] T024 [P] [US3] Add channel Feeds panel and live maintenance scenarios in `web/tests/channel_feeds.test.cjs`.
- [X] T025 [US3] Implement authorized list, edit preview, edit, pause/resume and delete in `zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py` and `zproject/urls.py`. Preserve attribution and seen history, revalidate moves and settings, invalidate stale work, reset validators when required, and audit changes by field name and deletion in `zerver/models/realm_audit_logs.py`.
- [X] T026 [US3] Implement threshold notice and seven-day auto-pause in `zerver/actions/channel_feed_health.py` and call it from poll finalization in `zerver/actions/channel_feeds.py`. Use the data model's failure transitions, safe notice text and topic expansion. Reset the streak on success or manual resume and tolerate missing notice messages.
- [X] T027 [US3] Publish post-commit invalidations to each eligible channel audience in `zerver/actions/channel_feed_events.py`, `zerver/lib/event_schema.py` and `zerver/lib/events.py`, including independent old/new channel notifications for moves.
- [X] T028 [US3] Add channel listing, maintenance controls and event handling in `web/src/stream_settings_ui.ts`, `web/src/channel_feed_editor.ts`, `web/templates/stream_settings/channel_feeds.hbs` and `web/src/server_events_dispatch.js`. Refresh or clear on permission changes and retain omitted write-only values without displaying them.

## Phase 6 — User Story 4: Add a company-network feed (P1)

**Goal** — Allow administrators to opt a source into operator-approved internal destination access.

**Independent test** — Preview, save and poll an approved internal fixture as an administrator, see the building icon, and verify denial for an unapproved destination or unauthorized actor.

- [X] T029 [P] [US4] Add company-network preview/edit policy and polling regressions in `zerver/tests/test_channel_feeds.py`, including revocation of destination approval, secret-free outputs and role changes.
- [X] T030 [P] [US4] Add role-gated editor and building-icon scenarios in `web/e2e-tests/channel-feeds.test.ts`.
- [X] T031 [US4] Add operator-managed destination approvals in `zproject/default_settings.py`, `zproject/prod_settings_template.py` and `zerver/lib/channel_feed_fetch.py`. Enforce approvals for preview, save and polling including redirects and proxy-resolved connections. Verify enforcement at the connecting hop before enabling internal traffic.
- [X] T032 [US4] Enforce owner/admin changes in `zerver/lib/channel_feed_settings.py`, `zerver/views/channel_feeds.py` and `zerver/actions/channel_feeds.py`, with validator reset and audit of the setting change. Expose controls and icon in `web/src/channel_feed_editor.ts`, `web/templates/channel_feed_editor.hbs` and `web/templates/stream_settings/channel_feeds.hbs`.

## Phase 7 — User Story 5: Transfer feed definitions between organizations (P2, GA)

**Goal** — Transfer portable feed definitions with destination mapping and restore private settings locally.

**Independent test** — Round-trip public and private definitions across realms with matching and fallback channels, including a nested generic OPML file and an invalid entry.

- [X] T033 [P] [US5] Write import/export contract and isolation regressions in `zerver/tests/test_channel_feed_transfer.py` for GA gating, role/access, attachment, bounds, per-entry results, defaults, matching/fallback, redaction and fresh paused private entries.
- [X] T034 [P] [US5] Add transfer UI scenarios in `web/e2e-tests/channel-feed-transfer.test.ts` for fallback selection, mixed results and GA gating.
- [X] T035 [US5] Parse bounded safe OPML and emit OPML 2.0 in `zerver/lib/channel_feed_opml.py`. Apply [data-model.md](data-model.md) definitions for `FeedTransferEntry.display_name`, `FeedTransferEntry.safe_source_address`, `FeedTransferEntry.destination_channel_name`, `FeedTransferEntry.topic`, `FeedTransferEntry.interval`, `FeedTransferEntry.auth_method` and `FeedTransferEntry.restoration_markers`. Support nested generic outlines and Zulip metadata.
- [X] T036 [US5] Implement GA-gated export/import in `zerver/actions/channel_feed_transfer.py`, `zerver/views/channel_feed_transfer.py` and `zproject/urls.py`. Resolve channels case-insensitively with same-realm fallback, validate document before writes, isolate per-entry transactions and outcomes, and leave private settings for local restoration. Implement imported first activation and initial-send allowance in `zerver/actions/channel_feeds.py`.
- [X] T037 [US5] Add organization transfer UI in `web/src/settings_org.ts`, `web/src/channel_feed_transfer.ts` and `web/templates/channel_feed_transfer.hbs`, including attachment download, fallback picker, upload and per-entry outcomes.

## Phase 8 — Polish and cross-cutting concerns

- [X] T038 [P] Document versioned endpoints, feature-level negotiation and changes in `zerver/openapi/zulip.yaml`, endpoint pages under `api_docs/` and feature entries created with `tools/create-api-changelog`. Document beta endpoints with the beta increment and GA operations with the GA increment.
- [X] T039 [P] Document subscriptions, maintenance, internal prerequisites, reader links and transfer in `starlight_help/src/content/docs/channel-feeds.md`. Add the legacy RSS replacement entry point for eligible organizations and document validating delivery before stopping the old process.
- [X] T040 [P] Validate prior-release schema compatibility and run migration, feature backend, Node and lint checks in `specs/001-channel-feeds/quickstart.md`. Verify API, worker, reader and UI gate consistency across operator, beta and GA states.
- [ ] T041 [P] Run the manual browser, RSS handover, usability and mixed-load scenarios in `specs/001-channel-feeds/quickstart.md` and `.claude/rules/ui-testing.md`. Record SC-001–003 and SC-005 outcomes, and establish SC-004 aggregate reporting against the pre-launch support baseline for GA plus 90 days.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US3 → US4
                 └→ US2
US4 → US5 (also requires US3)
US1 + US2 + US3 + US4 → Beta validation and release
Beta increment + US5 → GA validation and release
```

US2 backend work can start after the foundation. Coordinate shared edits to migrations, audit constants, routes and web menu files with US1. US3 uses the US1 delivery lifecycle. US4 uses the US3 edit and listing surfaces. US5 uses US1 delivery and US3 maintenance, plus US4 policy when restoring local company-network settings. Work in task order within a phase except for the pairs below. Write each story's regressions before its implementation and check that they fail for the intended missing behavior.

## Parallel execution examples

| Story | Parallel work |
| --- | --- |
| US1 | Write backend regressions T006 and browser scenarios T007 together. After test authoring, build transport T008 and parsing/rendering T009 independently. |
| US2 | Write backend T014 and browser T015 coverage together. After T016, implement continuity T017 and authority T018 independently. |
| US3 | Write lifecycle regressions T023 and panel coverage T024 together. |
| US4 | Write destination policy regressions T029 and UI scenarios T030 together. |
| US5 | Write transfer contract regressions T033 and browser scenarios T034 together. |

After story integration, API documentation T038, help content T039, automated verification T040 and hands-on validation T041 can proceed in parallel with separate validation environments where needed.

## Implementation strategy

1. Complete setup and foundation, then demonstrate US1 end to end as the MVP checkpoint.
2. Add reader links, subscriber maintenance and company-network access. Complete the applicable documentation and run beta checks before releasing them together for the planned 2027-03-29 beta.
3. Add OPML and run transfer and rollout checks for the planned 2027-06-07 GA. Measure the GA-plus-90-days targets on the schedule in the specification.
