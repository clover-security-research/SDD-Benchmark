---
description: "Implementation tasks for Channel Feeds"
---

# Tasks for Channel Feeds

Design inputs are [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), the [beta interfaces](contracts/interfaces.md), the [OPML contract](contracts/opml.md), and [quickstart.md](quickstart.md).

[P] identifies work that can run concurrently with the tasks named in the parallel examples. Write the scoped contract and regression tests before their implementing tasks and verify that the missing behavior causes the expected failures.

## Phase 1 — Setup

- [ ] T001 Prepare the provisioned development environment and controlled HTTP fixture, test accounts, channels and operator test secrets using `tools/provision`, `tools/run-dev` and `specs/001-channel-feeds/quickstart.md`.

## Phase 2 — Foundation

- [ ] T002 Add the default-enabled availability gate for supported plans, separate GA transfer flag, operator network and key configuration, and safe bootstrap availability in `zproject/default_settings.py`, `zerver/lib/feed_availability.py` and `zerver/lib/events.py`.
- [ ] T003 [P] Add additive schema and model registration in `zerver/models/channel_feeds.py`, `zerver/models/realms.py`, `zerver/models/users.py`, `zerver/models/__init__.py` and a new migration under `zerver/migrations/`. Implement the canonical definitions in `data-model.md` for `Channel feed.id`, `Channel feed.realm`, `Channel feed.destination`, `Channel feed.creator`, `Channel feed.interval`, `Channel feed.topic template`, `Channel feed.auth mode`, `Channel feed.safe source projection`, `Channel feed.encrypted secret payload`, `Channel feed.key identifier`, `Channel feed.approved origin`, `Channel feed.internal designation`, `Channel feed.activation state`, `Channel feed.configuration revision`, `Poll state.feed`, `Poll state.next due time`, `Poll state.lease`, `Poll state.expiry`, `Poll state.last status/time`, `Poll state.conditional validators`, `Poll state.consecutive failure count`, `Poll state.first failure timestamp`, `Poll state.notice message reference`, `Poll state.initial-delivery flag`, `Seen item.feed`, `Seen item.stable identity digest`, `Seen item.first-seen time`, `Seen item.posted message`, `Realm feed settings.group permission for creation`, `Realm feed settings.managed Feed Bot reference`, `Feed view.opaque ID`, `Feed view.realm`, `Feed view.kind`, `Feed view.canonical narrow`, `Feed view.topic target`, `Feed view.personal owner`, `Topic target.stable opaque ID`, `Topic target.current stream`, `Topic target.normalized topic coordinate`, `Topic target.canonical target` and `Personal link generation.per-user random generation`.
- [ ] T004 [P] Register safe audit types for create, update, delete, internal designation and personal link reset in `zerver/models/realm_audit_logs.py`.
- [ ] T005 Wire the Members-default creation group into realm initialization, owner/admin permission settings and event bootstrap in `zerver/actions/create_realm.py`, `zerver/actions/realm_settings.py`, `zerver/views/realm.py` and `zerver/lib/events.py`. Enforce the group permission defined by `data-model.md` for `Realm feed settings.group permission for creation`.

## Phase 3 — US1 Subscribe a topic to an external feed (P1)

**Goal** Provision an organization-owned subscription from preview through unattended delivery.

**Independent test** Preview a five-item fixture, save into a private channel, confirm the same three items post once, then deactivate the creator and publish another item. Verify a safe diagnostic for invalid content.

- [ ] T006 [P] [US1] Add management contract and delivery tests in `zerver/tests/test_channel_feeds.py` for preview/create/list, group and destination eligibility, private bot join, secret redaction, format coverage, caps, conditional fetch, redirects, creator departure, blocked posting and retried or concurrent delivery.
- [ ] T007 [P] [US1] Add dialog and list behavior tests in `web/tests/channel_feeds.test.cjs` for preview, defaults, write-only inputs, safe errors and availability.
- [ ] T008 [P] [US1] Implement bounded source retrieval and credential protection in `zerver/lib/feed_fetch.py` and `zerver/lib/feed_credentials.py`, applying the shared destination policy at connection time, including redirects, and implementing the origin, validator, encryption and safe error rules in research.md and contracts/interfaces.md. Enforce `data-model.md` for `Channel feed.approved origin`, `Channel feed.auth mode`, `Channel feed.encrypted secret payload`, `Channel feed.key identifier`, `Channel feed.safe source projection` and `Poll state.conditional validators`.
- [ ] T009 [P] [US1] Implement hardened RSS, Atom and JSON Feed normalization, deterministic ordering, item identity, topic expansion and safe Zulip Markdown rendering in `zerver/lib/feed_items.py`, using `data-model.md` for `Seen item.stable identity digest` and `Channel feed.topic template`. Apply the formatting and summary budget from FR-007.
- [ ] T010 [US1] Provision the managed bot and implement fresh-snapshot creation, private join, eligibility checks, atomic initial posting and seen decisions in `zerver/actions/channel_feeds.py` and `zerver/actions/create_realm.py`, applying `data-model.md` for `Channel feed.destination`, `Channel feed.creator`, `Realm feed settings.managed Feed Bot reference`, `Poll state.initial-delivery flag` and `Seen item.posted message`.
- [ ] T011 [US1] Implement due scans, queue registration, lease claims and polling in `zerver/management/commands/poll_channel_feeds.py`, `puppet/zulip/templates/cron.template.erb`, `zerver/worker/queue_processors.py` and `zerver/actions/channel_feeds.py`. Apply `data-model.md` for `Poll state.next due time`, `Poll state.lease`, `Poll state.expiry`, `Poll state.conditional validators`, `Channel feed.configuration revision` and `Seen item.stable identity digest`. Commit result decisions atomically, remember overflow, clear validators when posting is suppressed, and persist approved permanent redirect updates.
- [ ] T012 [US1] Expose preview, create and list per the beta contract in `zerver/views/channel_feeds.py` and `zproject/urls.py`. Emit post-commit safe create audit and access-filtered list/add events through `zerver/lib/events.py` and `zerver/lib/event_schema.py`.
- [ ] T013 [US1] Wire the shared add dialog, channel and organization lists, creation group setting, safe status and visibility/reconnect reconciliation into `web/src/channel_feeds.ts`, `web/src/stream_popover.ts`, `web/src/settings_streams.ts`, `web/src/settings_org.ts`, `web/src/server_events_dispatch.js` and `web/templates/settings/channel_feeds.hbs`.

## Phase 4 — US2 Follow a Zulip view in a feed reader (P1)

**Goal** Provide personal and web-public reader URLs with current authorization and durable view identity.

**Independent test** Open private-topic and personal-view URLs without a Zulip session. Move or rename the topic, remove and restore access with a warmed cache, reset links, and verify anonymous web-public output separately.

- [ ] T014 [P] [US2] Add issuance, reset and reader contract tests in `zerver/tests/test_feed_links.py` covering all narrow types, both formats, topic renames/moves/merges, partial moves, channel lifecycle, visibility changes, access restoration, stale validators, edits/deletes, malformed parameters, wrong realm and deactivation/reactivation.
- [ ] T015 [P] [US2] Add copy-menu and confirmed reset tests in `web/tests/feed_links.test.cjs`.
- [ ] T016 [P] [US2] Extract reusable repeatable-read authorized selection and hydration in `zerver/views/message_fetch.py` and `zerver/lib/narrow.py` with viewer-relative and anonymous web-public semantics and coverage of existing message fetch behavior.
- [ ] T017 [P] [US2] Implement durable descriptor canonicalization and whole-topic lifecycle hooks in `zerver/lib/feed_views.py` and `zerver/actions/message_edit.py`, implementing `data-model.md` for `Feed view.kind`, `Feed view.canonical narrow`, `Feed view.topic target`, `Feed view.personal owner`, `Topic target.current stream`, `Topic target.normalized topic coordinate` and `Topic target.canonical target`. Use stable channel and DM participant IDs and preserve arbitrary search semantics.
- [ ] T018 [P] [US2] Implement realm-bound signing and account lifecycle rotation in `zerver/lib/feed_link_signing.py` and `zerver/actions/users.py`, using `data-model.md` for `Personal link generation.per-user random generation`. Sign the owner, view, format, generation and link mode, and audit explicit resets.
- [ ] T019 [P] [US2] Implement Atom and JSON Feed 1.1 serialization in `zerver/lib/feed_representations.py` with stable realm/message identity, absolute safe HTML references, sender, avatar, timestamp, permalink and Atom edit time.
- [ ] T020 [US2] Implement issuance, reset and both reader routes in `zerver/views/feed_links.py` and `zproject/urls.py`. Enforce the reader contract, select at most 50 current messages before cache and ETag decisions, fingerprint all serialized fields and renderer version, meet the freshness bound, and prevent bearer parameters from entering application, proxy and tracing logs. Apply the logging configuration in `puppet/zulip/files/nginx/zulip-include-frontend/app`.
- [ ] T021 [US2] Add localized copy options across current-view menus and confirmed reset in personal settings using `web/src/feed_links.ts`, `web/src/narrow_banner.ts`, `web/src/settings_account.ts` and `web/templates/settings/feed_links.hbs`.

## Phase 5 — US3 Maintain an existing feed (P2)

**Goal** Let eligible maintainers manage subscriptions and receive actionable health notices.

**Independent test** As a subscribed non-creator, pause, move and edit a seeded feed, then resume with mixed seen and unseen identities. Check one failure notice and its update at automatic pause.

- [ ] T022 [P] [US3] Add PATCH/DELETE contract and clock-driven worker tests in `zerver/tests/test_channel_feeds.py` for creator/admin/subscriber authorization, invisible IDs, history retention, edit/lease races, archive/reopen, three failures, 304 recovery, seven-day pause and event filtering.
- [ ] T023 [P] [US3] Add edit, pause, resume and delete interaction tests in `web/tests/channel_feeds.test.cjs`.
- [ ] T024 [US3] Implement edit, move, pause, resume, delete and failure transitions in `zerver/actions/channel_feeds.py`, applying `data-model.md` for `Channel feed.id`, `Channel feed.creator`, `Channel feed.activation state`, `Channel feed.configuration revision`, `Poll state.last status/time`, `Poll state.consecutive failure count`, `Poll state.first failure timestamp` and `Poll state.notice message reference`. Reset fetch-dependent state on input changes, preserve history, edit the single incident notice on auto-pause, and enforce the safe notice budget.
- [ ] T025 [US3] Expose maintenance API and access-filtered update/remove events in `zerver/views/channel_feeds.py`, `zproject/urls.py` and `zerver/lib/event_schema.py`, with changed-field-name audits and explicit credential replacement/clearing.
- [ ] T026 [US3] Add maintenance controls and status in `web/src/channel_feeds.ts` and `web/templates/settings/channel_feeds.hbs` using current server permissions and empty replacement fields.

## Phase 6 — US4 Subscribe to a company-network feed (P2)

**Goal** Allow administrators to designate sources reachable under operator policy.

**Independent test** As an admin, preview and save an approved source, verify delivery and the building icon, then confirm a regular member cannot designate the source or change its approved address.

- [ ] T027 [P] [US4] Extend preview/create/update contract and worker coverage in `zerver/tests/test_channel_feeds.py` for operator approval, admin authorization, consistent preview/poll decisions and safe designation audits.
- [ ] T028 [P] [US4] Add admin designation and building icon UI tests in `web/tests/channel_feeds.test.cjs`.
- [ ] T029 [US4] Connect the operator allowlist to the shared fetch policy and require owner/admin authority for designation and designated source changes in `zerver/lib/feed_fetch.py`, `zerver/actions/channel_feeds.py` and `zerver/views/channel_feeds.py`. Apply `data-model.md` for `Channel feed.internal designation` and `Channel feed.approved origin`. Audit designation transitions.
- [ ] T030 [US4] Add admin designation inputs and the accessible building indicator in `web/src/channel_feeds.ts` and `web/templates/settings/channel_feeds.hbs`.

## Phase 7 — US5 Transfer feed subscriptions (P3)

**Goal** Transfer routing and safe configuration with GA-gated OPML import and export.

**Independent test** Round-trip matching and fallback channels across realms and import nested third-party outlines. Check that credential-bearing and approval-dependent subscriptions stay pending and secrets are absent.

- [ ] T031 [P] [US5] Add OPML import/export contract tests for gating, admin permissions, safe projection, nested outlines, bounded input, channel mapping, per-row reports, pending activation and first scheduled delivery in `zerver/tests/test_channel_feed_opml.py`.
- [ ] T032 [P] [US5] Add import/export interaction tests in `web/tests/channel_feed_opml.test.cjs`.
- [ ] T033 [US5] Implement bounded OPML 2.0 parsing and export in `zerver/lib/channel_feed_opml.py` per contracts/opml.md. Apply `data-model.md` for `OPML transfer.title`, `OPML transfer.safe address`, `OPML transfer.route`, `OPML transfer.interval`, `OPML transfer.auth mode` and `OPML transfer.internal designation`. Omit credential values, unsafe address components and runtime state.
- [ ] T034 [US5] Implement target-realm mapping, safe outcomes, pending setup and ready imports in `zerver/actions/channel_feed_opml.py`, `zerver/views/channel_feeds.py` and `zproject/urls.py`. Enforce admin and GA gates, shared destination and audit controls, and `data-model.md` for `Channel feed.activation state`, `Channel feed.id` and `Poll state.initial-delivery flag`. Schedule ready imports with fresh history and initial delivery semantics.
- [ ] T035 [US5] Add gated export, upload, fallback selector and result presentation in `web/src/channel_feed_opml.ts` and `web/templates/settings/channel_feed_opml.hbs`.

## Phase 8 — Polish and cross-cutting acceptance

- [ ] T036 [P] Add FR-017 legacy setup eligibility and an administrator-confirmed entry when provenance is unavailable in `zerver/lib/integrations.py`, `templates/zerver/integrations/rss.md` and `web/src/channel_feeds.ts`. Open setup while keeping the legacy integration running.
- [ ] T037 [P] Document endpoint, event and realm setting changes in `zerver/openapi/zulip.yaml` and create the matching entry under `api_docs/unmerged.d/` using `tools/create-api-changelog`, including distinct beta and GA availability.
- [ ] T038 [P] Document user workflows and operator key, network, enablement and rollback configuration in `starlight_help/src/content/docs/channel-feeds.mdx` and `docs/production/settings.md`.
- [ ] T039 Instrument safe active-feed counts by organization, delivered item and request counts, failures by cause, queue delay and representation hit rate in `zerver/lib/feed_metrics.py`, `zerver/actions/channel_feeds.py` and `zerver/views/feed_links.py`.
- [ ] T040 Run scoped backend tests, Node tests, lint, additive migration and disable/rollback checks, and the browser matrix in `specs/001-channel-feeds/quickstart.md` using `tools/test-backend`, `tools/test-js-with-node`, `tools/lint` and `.claude/skills/visual-test/SKILL.md`. Exercise permissions and access changes with warmed responses, and check credential and bearer redaction across all output surfaces.
- [ ] T041 Run and record the adoption baseline, representative first-attempt usability checks and matched 300-feed/300-reader messaging-load comparison in `specs/001-channel-feeds/quickstart.md`. Record p95 growth, cache hits, reader latency and queue delay. Evaluate cache reuse, adoption and legacy RSS ticket volume against SC-004 and SC-005 at GA +90 days.

## Dependencies and execution order

- Setup → Foundation → US1 and US2. US2 is independent of US1, with URL registration and shared settings files edited in sequence.
- US1 → US3 and US4. Run US3 before integrating US4 because they extend the same actions, views, tests and panel. US4 can be verified using US1 preview/create/poll with seeded feeds for edit scenarios.
- US1 + US3 + US4 → US5. Transfer reuses management, pending-state and internal-approval controls. It can be tested with seeded subscriptions and requires no outbound links.
- Complete each story's tests before its implementation. Within US2, T020 follows T016–T019. Cross-cutting verification follows the implementation and instrumentation for the release being tested.

## Parallel execution examples

| Story | Concurrent tasks |
| --- | --- |
| US1 | T006 backend and T007 web tests. After the tests, T008 transport and T009 normalization. |
| US2 | T014 backend and T015 web tests. After the tests, T016 selection, T017 descriptors, T018 signing and T019 serialization. |
| US3 | T022 backend and T023 web tests. |
| US4 | T027 backend and T028 web tests. |
| US5 | T031 backend and T032 web tests. |

T003 and T004 can run together after setup. T036–T038 can run together after the relevant story integrations. Run T039 after T036 if they overlap with inbound integration work.

## Implementation strategy

Validate US1 first as the smallest independently useful increment. Deliver both P1 stories and the remaining beta requirements, including maintenance, designated sources and legacy setup, for the 2027-03-29 beta target. Add GA-gated OPML for the 2027-06-07 GA target. Apply documentation and acceptance tasks to each release's applicable scope and record the post-GA measurements when due.
