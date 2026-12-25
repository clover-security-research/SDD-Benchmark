---
description: "Implementation tasks for Channel Feeds"
---

# Tasks: Channel Feeds

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/channel-feeds.md) and [validation guide](quickstart.md). Implementation paths below are relative to the repository root. Field citations use the record and field descriptions from the data-model table, including its prose field names.

## Phase 1 — Setup

- [X] T001 Prepare the two-realm test environment in specs/001-channel-feeds/quickstart.md using tools/provision. Establish a baseline with the listed backend, Node, API and help test commands. Set up deterministic public and company-only fixture services and a controlled clock for worker tests.

## Phase 2 — Foundation

- [X] T002 Implement the shared entitlement predicate and instance switch in zproject/default_settings.py and zerver/lib/channel_feeds.py. Cover all self-hosted tiers, Cloud Standard including sponsored Standard, and Plus in zerver/tests/test_channel_feed_capability.py. Expose effective availability through zerver/lib/events.py. All later endpoints, commit paths, workers and UI entry points must consult it. Disabling preserves state.
- [X] T003 Implement the realm setting in zerver/models/realms.py and group-setting validation, register state and migration using the existing custom emoji group pattern. Initialize new and upgraded realms and test defaults and disallowed selections in zerver/tests/test_channel_feed_capability.py. Canonical field: data-model.md → Realm configuration.can_add_channel_feed_group.
- [X] T004 Define shared audit events in zerver/models/realm_audit_logs.py and redacted audit helpers in zerver/actions/channel_feeds.py for committed creation, edits, deletion, network approvals and personal link resets. Canonical fields in data-model.md: Audit and measurements.actor, Audit and measurements.realm, Audit and measurements.feed ID, Audit and measurements.changed field names.

## Phase 3 — US1: Bring a news feed into a topic (P1, MVP)

**Independent test** — Preview a five-item blog from the channel menu. The topic stays empty. Save, publish one bulletin and poll twice. Expect four distinct bot messages, including exactly the three previewed items.

- [X] T005 [P] [US1] Write preview, create and authorized list contract tests in zerver/tests/test_channel_feeds.py against contracts/channel-feeds.md, including defaults, permissions, private destinations, errors, secret-free projections and atomic rollback.
- [X] T006 [P] [US1] Add RSS/RDF, Atom and JSON fixtures and parser, fetch and delivery tests in zerver/tests/test_channel_feed_delivery.py covering quickstart.md cases for ordering, missing IDs, duplicate and overflow history, limits, validators, stale jobs, retry and archive races.
- [X] T007 [US1] Add inbound tables and migrations with models in zerver/models/channel_feeds.py and exports in zerver/models/__init__.py. Apply data-model.md fields ChannelFeed.Stable ID, ChannelFeed.realm, ChannelFeed.creator FK, ChannelFeed.destination stream, ChannelFeed.display name, ChannelFeed.topic template, ChannelFeed.interval, ChannelFeed.auth method, ChannelFeed.display host, ChannelFeed.optional portable URL, ChannelFeed.protected source settings, ChannelFeed.company flag, ChannelFeed.approved service/origin and destination ID, ChannelFeed.revision, ChannelFeed.state and ChannelFeed.initial-delivery flag. Enforce the indexed and unique relationships for data-model.md fields Delivery state.Next due time, Delivery state.expiring claim token and revision, Delivery state.ETag/Last-Modified, Delivery state.last attempt/success time, Delivery state.safe status, Delivery state.first failure time, Delivery state.count, Delivery state.nullable current notice message, Seen item.Feed FK, Seen item.digest of exact normalized source identifier and Seen item.Optional delivered message FK.
- [X] T008 [US1] Provision the per-realm Feed Bot in zerver/lib/onboarding.py and backfill existing realms idempotently via a data migration. Test an upgrade, rerun and new realm in zerver/tests/test_channel_feed_delivery.py before enabling producers.
- [X] T009 [P] [US1] Provision versioned installation keys in scripts/setup/generate_secrets.py and implement authenticated private-settings storage in zerver/lib/channel_feed_secrets.py with explicit portable-URL validation, missing-key rejection and batched key rotation in zerver/management/commands/rotate_channel_feed_keys.py.
- [X] T010 [P] [US1] Normalize bounded RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 documents in zerver/lib/channel_feed_parser.py. Use defusedxml or JSON on bytes, stable identity and date/source ordering. Render FR-007 formatting with safe links, escaped substitutions and inert mentions using zerver/lib/markdown/from_html.py. Apply the plan's missing-metadata fallbacks and summary limit.
- [X] T011 [US1] Build the common preview/save/poll fetcher in zerver/lib/channel_feed_fetch.py using zerver/lib/outgoing_http.py. Enforce approved public egress at connection time, validate every redirect, bind all four auth choices to origin, require HTTPS for secrets and reject forbidden headers. Implement conditional GET, bounded decoded streaming, deadline and permanent redirect adoption per FR-006. Produce inert bounded diagnostics or the fixed omission message per contract. Keep private settings and bodies out of logs.
- [X] T012 [US1] Implement preview and save in zerver/actions/channel_feeds.py with create-group and destination checks, shared title defaults, interval and topic-template validation after substitution. Refetch on save, then atomically subscribe the bot if needed, send up to three messages using normal actions, mark every valid item seen, initialize scheduling and audit creation. Preview has no durable effects.
- [X] T013 [US1] Implement due dispatch in zerver/management/commands/dispatch_channel_feeds.py and bounded polling in zerver/worker/channel_feeds.py. Configure supervision in puppet/zulip/templates/supervisor/zulip.conf.template.erb. Follow data-model.md claim/lock transitions, queue only IDs/revision, fetch outside locks, atomically commit seen history, ten-plus-summary delivery and scheduling. Suppress archived destinations and reject changed claims, entitlements or approvals before posting.
- [X] T014 [US1] Expose preview, create and optionally channel-filtered list in zerver/views/channel_feeds.py and zproject/urls.py. Use one safe projection for list, register and committed add events in zerver/lib/events.py. Document and test each API and event in zerver/openapi/zulip.yaml with matching feature-level entries from tools/create-api-changelog.
- [X] T015 [US1] Implement the shared accessible add/preview form in web/src/channel_feeds.ts and web/templates/channel_feed_form.hbs, including destination picker, defaults, auth inputs and preview feedback. Wire web/src/stream_popover.ts and organization settings to the same form and expose the admin group picker. Test both entry points and permission gating in web/tests/channel_feeds.test.cjs.
- [X] T016 [US1] Add the eligible active zulip_rss replacement entry via zerver/lib/integrations.py. Preselect available nonsecret settings, collect missing values and explain how to confirm initial delivery before stopping the old poller in starlight_help/src/content/docs/external-channel-feeds.mdx.

## Phase 4 — US2: Follow a Zulip view outside the app (P1)

**Independent test** — In cookie-free readers, compare two users’ mentions, a guest conversation and a visitor’s topic with their current web views. Replay prior ETags after a move, access loss, reset and privatization.

- [X] T017 [P] [US2] Write issuance, reset, spectator and reader contract tests in zerver/tests/test_channel_feed_readers.py for both formats, all narrow classes, empty views, identity isolation, authorization before 304, malformed or foreign links, deactivation and stable item IDs through edits/deletions.
- [X] T018 [P] [US2] Add binding lifecycle cases in zerver/tests/test_message_move_topic.py for empty topics, splits, repeated moves, name reuse, anchor deletion and inaccessible destinations.
- [X] T019 [US2] Add migrations and reader state in zerver/models/users.py and zerver/models/channel_feeds.py following data-model.md fields Reader state.Per-account reset generation, Reader state.realm, Reader state.immutable path discriminator, Reader state.original topic/channel, Reader state.current topic/channel and Reader state.optional original anchor ID. Update indexed bindings transactionally with full and partial moves in zerver/actions/message_edit.py per research.md.
- [X] T020 [US2] Implement strict route encoding, issuance, reset and verification in zerver/lib/channel_feed_links.py and zerver/views/channel_feed_links.py using the existing narrow codec and Django signing per contract. Preserve the original path and stable operands, handle empty narrow and both binding forms, ignore ambient cookies on reads, check current realm/account and spectator eligibility, and audit reset.
- [X] T021 [US2] Query current access and newest visible matches in a repeatable-read snapshot using zerver/lib/narrow.py and serialize Atom/JSON in zerver/lib/channel_feed_reader.py. Include the specified metadata, attachment protections and deterministic empty results. Cache only byte-equivalent authorized representations, omit bearer URLs, and apply private revalidation, exact ETags and expiry per contract.
- [X] T022 [US2] Register issuance, public issuance, reset and reader GET routes in zproject/urls.py, document operations and examples in zerver/openapi/zulip.yaml with tools/create-api-changelog, and suppress sensitive feed paths/query data in application and proxy request logging. Verify log redaction in zerver/tests/test_channel_feed_readers.py.
- [X] T023 [US2] Implement accessible personal/public Copy feed link actions in web/src/message_view_header.ts and reset in web/src/settings_account.ts. Test responsive menus, spectator-only action, copy feedback and reset messaging in web/tests/channel_feed_links.test.cjs. Explain both formats and revocation in starlight_help/src/content/docs/follow-a-view-in-a-feed-reader.mdx.

## Phase 5 — US3: Keep a team feed running (P1)

**Independent test** — Deactivate the creator, then have a subscriber pause, edit, move and resume a feed with overlapping entries. Confirm attribution and unseen-only delivery. Advance a failing source through the notice and pause thresholds.

- [X] T024 [P] [US3] Write PATCH/DELETE, register and audience-change contract tests in zerver/tests/test_channel_feed_management.py for creators, subscribers, administrators and outsiders, including known-ID pause/delete without destination disclosure.
- [X] T025 [P] [US3] Test recovery, separate failure streaks, retention-deleted notices, archive suspension and stale work after management actions in zerver/tests/test_channel_feed_delivery.py using a controlled clock.
- [X] T026 [US3] Implement partial edits, moves, pause/resume and delete in zerver/actions/channel_feeds.py and zerver/views/channel_feeds.py. Preserve creator and seen history, validate destination and replacement credentials, clear source validators, invalidate claims and audit changed fields. Register and document PATCH/DELETE in zproject/urls.py and zerver/openapi/zulip.yaml with feature-level entries.
- [X] T027 [US3] Implement failure accounting in zerver/worker/channel_feeds.py. Post one safe notice on the third failure, update or replace it on seven-day pause, clear streak on success including 304, and isolate notice contents across moves.
- [X] T028 [US3] Publish committed remove/add/update events to old-only, new-only and continuing viewers in zerver/lib/events.py. Reconcile feed visibility on membership/permission changes. Update event schemas in zerver/openapi/zulip.yaml and client state in web/src/channel_feeds.ts.
- [X] T029 [US3] Implement Channel settings → Feeds through web/src/settings_streams.ts and web/templates/channel_feed_form.hbs. Display all contracted health and attribution fields and permission-checked controls, with write-only replacement inputs. Cover simultaneous old/new channel views and creator deactivation in web/tests/channel_feeds.test.cjs.

## Phase 6 — US4: Connect an internal service (P1)

**Independent test** — Fail ordinary preview of a company-only fixture, approve it as an administrator, save and poll. Confirm a subscriber sees the building icon and can pause. Changing the origin or audience must require fresh approval.

- [X] T030 [P] [US4] Test authorization and secrecy for preview with saved settings, create, edit, redirects, worker commits and destination moves in zerver/tests/test_channel_feed_company.py. Assert no requests to unapproved services and no leaked private-body markers in diagnostics, audits, events or logs.
- [X] T031 [P] [US4] Configure realm-scoped approved-service egress in puppet/zulip/manifests/channel_feed_egress.pp and document deployment and DNS/connection-time enforcement in docs/production/channel-feeds.md. Keep ordinary fetches under the public policy and fail closed without an effective policy.
- [X] T032 [US4] Enforce administrator designation and approval bound to service, origin and output destination in zerver/actions/channel_feeds.py, zerver/lib/channel_feed_fetch.py and zerver/worker/channel_feeds.py for preview, save, edit and scheduled delivery. Audit approval changes, require fresh cross-origin auth and document the API changes in zerver/openapi/zulip.yaml with feature-level entries.
- [X] T033 [US4] Add the admin-only retry after unreachable preview and accessible building icon in web/src/channel_feeds.ts and web/templates/channel_feed_form.hbs. Cover subscriber pause, write-only replacements and reapproval in web/tests/channel_feeds.test.cjs and starlight_help/src/content/docs/external-channel-feeds.mdx.

## Phase 7 — US5: Consolidate organizations (P2, GA)

**Independent test** — Export public and authenticated subscriptions and import into a second realm with matching and missing channels. Inspect the XML, mapping and per-entry results. Verify incomplete feeds remain idle until completed locally.

- [X] T034 [P] [US5] Write import/export authorization and round-trip contract tests in zerver/tests/test_channel_feed_opml.py covering nested ordinary outlines, invalid entries, fallback eligibility, upload limits, secret omission, local approval and activation.
- [X] T035 [P] [US5] Implement bounded OPML 2.0 parsing and serialization in zerver/lib/channel_feed_opml.py following data-model.md fields OPML (interchange only).text/title, OPML (interchange only).xmlUrl, OPML (interchange only).channel name, OPML (interchange only).topic, OPML (interchange only).interval, OPML (interchange only).auth method and OPML (interchange only).Missing private fields. Document the Zulip namespace. Enforce contract limits and disable external entities and network reads.
- [X] T036 [US5] Map channels case-insensitively within the realm, validate all outlines before batch commit and return per-entry outcomes in zerver/actions/channel_feeds.py. Preserve portable settings, keep incomplete imports inert and use normal initialization when completed. Register GA-only admin import/export in zerver/views/channel_feeds.py and zproject/urls.py; version operations and examples in zerver/openapi/zulip.yaml.
- [X] T037 [US5] Add admin export, upload, fallback selection and results with missing-field completion in web/src/channel_feeds.ts. Exercise the workflow in web/tests/channel_feeds.test.cjs and document interchange in starlight_help/src/content/docs/external-channel-feeds.mdx.

## Phase 8 — Polish and release verification

- [X] T038 Implement privacy-safe counters and sampling in analytics/lib/counts.py with committed action, worker and reader instrumentation. Follow data-model.md fields Audit and measurements.committed posts, Audit and measurements.failures by bounded cause, Audit and measurements.daily requests, Audit and measurements.authorized cache hits and Audit and measurements.active feeds per realm. Verify retries and 304s against the documented denominators.
- [ ] T039 Validate each release slice using specs/001-channel-feeds/quickstart.md, including targeted backend, Node, API, help and lint commands, migration/restart trials, Puppeteer and visual checks for keyboard access, mobile width, translated strings and dark mode. Verify enterprise key backup/rotation and switch-off during in-flight work against docs/production/channel-feeds.md. Obtain migration and security review before rollout.
- [ ] T040 Execute the matched load trial in specs/001-channel-feeds/quickstart.md at beta readiness. Record topic-open p95 against the 5% limit, worker backlog, query time, origin requests and authorized reuse. Record partner journeys at the January check-in and evaluate adoption, ticket daily rate and reuse against SC-001–005 in specs/001-channel-feeds/spec.md at their specified milestones.

## Dependencies and parallel execution

Setup → Foundation → {US1, US2}. US1 → US3 → US4. US1–US4 together form beta. US5 reuses US3 management and US4 approval handling and ships at GA. Run the applicable polish and measurement tasks at each release gate. Sequence shared-file edits even when stories are otherwise independent.

| Story | Parallel execution example |
| --- | --- |
| US1 | T005 and T006 cover separate interfaces. T009 and T010 can proceed independently once the test contracts are established. |
| US2 | T017 and T018 cover separate reader and move contracts. |
| US3 | T024 and T025 exercise management and worker behavior in separate suites. |
| US4 | T030 can establish contract tests while T031 prepares the operator policy. |
| US5 | T034 can establish endpoint tests while T035 builds the standalone XML codec. |

## Implementation strategy

Use US1 as the first demonstrable MVP. Start with failing story tests, then implement and verify each independent scenario. Keep API examples, matching ZF changelog entries, tests and documentation with each separately releasable change. Review schema and provision keys, scoped egress and bot identities before enabling traffic. Validate Halden, Copperleaf, Northwind and Ostara journeys for the March 29 Cloud and Server 12.0-beta1 release. Add OPML for June 7 GA, then evaluate the 90-day measures.
