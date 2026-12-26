---
description: "Implementation tasks for Channel Feeds"
---

# Tasks: Channel Feeds

**Input and prerequisites** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md). Paths below are relative to the repository root. Field references use the record and field labels from the data model table. Proposed new modules follow the same path conventions as existing Zulip modules.

**Execution** — Write each story's acceptance tests first, observe the expected failures, then implement and run them with the change. Each checkbox is a work item. Group its code, tests and API documentation into independently passing commits. Tasks marked [P] can overlap as described below.

## Phase 1 — Setup

- [X] T001 Provision the development checkout with `tools/provision` and establish the test realms, actors, controllable clock, advancing source and isolated fixture routes described in `specs/001-channel-feeds/quickstart.md`. Keep fixture credentials synthetic.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Define shared instance, realm-plan and release-stage availability in `zproject/default_settings.py` and `zerver/lib/channel_feeds.py`; expose safe capabilities through `zerver/lib/events.py`. Cover sponsored Standard, Plus, self-hosted, disabled instances, unsupported Cloud tiers and independent GA gating in `zerver/tests/test_channel_feeds.py`.
- [X] T003 Provide installer-managed encryption key and route settings in `zproject/default_settings.py` after T002; implement versioned authenticated encryption, rotation support, input-only secret handling and host-only diagnostics in `zerver/lib/channel_feed_secrets.py`. Reject secret input before remote work if the key is missing. Enforce the research export-designation policy for private paths and token URLs.
- [X] T004 Add the Members-default realm group permission in `zerver/models/realms.py` and register it with existing realm creation, permission-setting and event machinery. Add realm audit event types in `zerver/models/realm_audit_logs.py` for create, changed field names, delete, approval changes and personal resets. Verify old-realm defaults and older-client registration in `zerver/tests/test_events.py` with additive migrations under `zerver/migrations/`.

## Phase 3 — US1 · Deliver a site's updates to a topic (P1)

**Goal and independent test** — Preview five blog entries from a channel. Expect three previews and an empty topic. Save, add a sixth entry and poll twice. Expect three initial posts and exactly one later post.

- [X] T005 [P] [US1] Cover preview/create contracts and delivery in `zerver/tests/test_channel_feeds.py`: permissions, saved-secret suppression, bad feed diagnostics, all feed versions, empty first success, paused first delivery, duplicate IDs, mixed seen/unseen entries, fourteen unseen items, 304, transaction rollback and lease recovery.
- [X] T006 [P] [US1] Cover both creation entry points, visible channel choices, defaults, preview and secret replacement controls in `web/tests/channel_feeds.test.cjs`.
- [X] T007 [US1] Add models in `zerver/models/channel_feeds.py`, register in `zerver/models/__init__.py` and generate the additive schema migration under `zerver/migrations/`. Implement [data-model.md](data-model.md) fields `ChannelFeed.ID`, `ChannelFeed.realm`, `ChannelFeed.destination Stream`, `ChannelFeed.durable creator UserProfile`, `ChannelFeed.display name`, `ChannelFeed.topic template`, `ChannelFeed.interval`, `ChannelFeed.paused flag`, `ChannelFeed.auth kind`, `ChannelFeed.public URL or encrypted private URL`, `ChannelFeed.display host`, `ChannelFeed.encrypted Basic pair or header name/value`, `ChannelFeed.credential origin` and `ChannelFeed.export designation`. Apply the listing index and allow incomplete import records.
- [X] T008 [US1] In `zerver/models/channel_feeds.py` implement [data-model.md](data-model.md) fields `Delivery state.One per feed`, `Delivery state.configuration revision`, `Delivery state.first-success flag`, `Delivery state.due time`, `Delivery state.lease ID/expiry`, `Delivery state.validator target and ETag/Last-Modified`, `Delivery state.last successful and attempted times`, `Delivery state.safe status/cause`, `Delivery state.first failure time`, `Delivery state.consecutive count`, `Delivery state.current notice Message ID`, `Seen item.Feed FK`, `Seen item.fixed-size digest of the normalized opaque GUID/ID or fallback absolute link` and `Seen item.nullable Message FK`. Include due index, deduplication uniqueness and deletion behavior in the schema migration.
- [X] T009 [US1] Provision the [data-model.md](data-model.md) `Feed Bot.Realm-local internal UserProfile` in `zerver/actions/create_realm.py` and backfill existing realms idempotently under `zerver/migrations/`. Verify migration from the prior schema and unique bot identity per realm in `zerver/tests/test_channel_feeds.py`.
- [X] T010 [P] [US1] Implement a shared bounded GET in `zerver/lib/channel_feed_fetch.py` using the policy-enforcing public proxy. Apply research.md deadlines, decoded-byte and hop limits across the whole request, exact-target validators, same-origin credentials, explicit redirect handling and safe permanent-target adoption. Require a configured route on every connection.
- [X] T011 [P] [US1] Normalize RSS including RDF, Atom and JSON Feed in `zerver/lib/channel_feed_items.py`. Implement opaque ID/link fallback, stable order, shared posting/preview formatting, topic expansion, author/date fallbacks, safe Markdown and link-only enclosures. Bound summaries, neutralize mentions and suppress secret-derived content, links and unsafe diagnostic excerpts.
- [X] T012 [US1] Implement ephemeral preview and authorized creation in `zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py` and `zproject/urls.py`. Validate typed source/auth inputs, key availability, group membership, live channel access, send and expanded-topic rules. Apply discovered defaults, scope saved-preview overrides to authorized maintainers, subscribe the Feed Bot privately, audit creation and schedule first delivery only when active. Document both endpoints in `zerver/openapi/zulip.yaml`.
- [X] T013 [US1] Implement due-row claims in `zerver/management/commands/deliver_channel_feeds.py` and bounded queue consumption in `zerver/worker/channel_feeds.py`; register and supervise both in development and production using `puppet/zulip/manifests/supervisor.pp` and existing queue conventions. Recheck availability, completeness, revision and lease before fetching and before committing. Keep I/O outside transactions.
- [X] T014 [US1] Commit all seen keys, Feed Bot messages, overflow, validators and timestamps atomically in `zerver/actions/channel_feeds.py` using `zerver/actions/message_send.py`. Re-fetch for the baseline, post selected entries oldest first, remember the entire response and handle valid 304s only after initialization. Validate final topics on every send and reschedule by interval.
- [X] T015 [US1] Wire translated shared creation/preview form in `web/src/channel_feeds.ts` and `web/templates/channel_feed_form.hbs` from `web/src/stream_popover.ts` and `web/src/settings_org.ts`. Support every creation field, public-export designation, pause and inert diagnostics. Match preview to actual posting and respect capability and permission flags.

## Phase 4 — US2 · Follow a Zulip view in a reader (P1)

**Goal and independent test** — Open two users' mentions links and an unsigned public topic signed out. Verify distinct live results, topic tracking, immediate loss of public access and owner-only reset in both formats.

- [X] T016 [P] [US2] Write issuance, reset and cookie-free reader contract tests in `zerver/tests/test_reader_feeds.py` for the full view matrix in quickstart.md, empty views, both representations, partial credentials, wrong realm, path changes, cache isolation, revocation, conditional responses and topic/anchor lifecycle.
- [X] T017 [P] [US2] Test copy and reset controls across personal, guest and spectator views in `web/tests/reader_feeds.test.cjs`, including encoded searches, DMs and group DMs.
- [X] T018 [US2] Add reader records and indexes in `zerver/models/channel_feeds.py` with additive migration under `zerver/migrations/`. Implement [data-model.md](data-model.md) fields `Reader state and binding.Per-user reset generation`, `Reader state and binding.binding ID`, `Reader state and binding.realm`, `Reader state and binding.owner`, `Reader state and binding.exact issued path`, `Reader state and binding.normalized terms with stable IDs`, `Reader state and binding.tracking topic/channel` and `Reader state and binding.optional anchor`. Initialize lazily and exclude bindings from general serialization.
- [X] T019 [US2] Implement scoped issuance, active binding reuse, Django signing and transactional audited reset in `zerver/actions/reader_feeds.py`. Resolve operands using `zerver/lib/url_decoding.py`; bind realm, owner, generation, binding and exact path independently of output format. In `zerver/actions/message_edit.py` track whole and partial moves with anchor fallback; revoke on deactivation in `zerver/actions/users.py`.
- [X] T020 [US2] Share the repeatable-read visibility query and viewer-specific rendering from `zerver/views/message_fetch.py` with `zerver/views/reader_feeds.py`. Apply current personal or spectator access before reuse or 304. Serialize the newest 50 visible messages to Atom and JSON Feed with required metadata, stable IDs and absolute URLs. Scope cache by principal/generation, realm, resolved view, representation and fresh projection fingerprint for at most five minutes.
- [X] T021 [US2] Register issuance/reset and exact-path Atom/JSON routes in `zproject/urls.py` and `zerver/views/reader_feeds.py`; implement contracts/interfaces.md media types, ETags, downstream revalidation, cookie independence and 404 rules. Redact paths and bearer queries from proxy, application, trace and error logs. Document authenticated and cookie-free interfaces in `zerver/openapi/zulip.yaml` and `api_docs/reader-feeds.md`.
- [X] T022 [US2] Add translated Copy feed link to shared view menus through `web/src/message_view_header.ts`, using `web/src/hash_util.ts` for the exact narrow. Offer unsigned links only for spectator-readable channel/topic views, including signed-out access. Wire Reset my feed links into personal Feeds settings in `web/src/reader_feeds.ts` and `web/src/settings_panel_menu.ts`.

## Phase 5 — US3 · Keep an organization's feed running (P1)

**Goal and independent test** — Deactivate the creator, verify continued delivery, then pause, move, edit and resume as a subscriber. Confirm attribution, history and a single failure notice updated on automatic pause.

- [X] T023 [P] [US3] Test list/PATCH/DELETE, saved preview, role and channel changes, secret keep/replace/clear, creator departure, stale leases, retry, move and failure-clock transitions in `zerver/tests/test_channel_feeds.py`.
- [X] T024 [P] [US3] Test scoped registration and add/update/remove events for moves and access changes in `zerver/tests/test_events.py`, including users gaining or losing visibility and users in both audiences.
- [X] T025 [US3] Implement filtered listing, maintenance authorization, partial updates and cancellation/deletion in `zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py` and `zproject/urls.py`. Preserve omitted values and deduplication history; invalidate stale claims/validators, retire moved notice references, revalidate destination and subscribe the bot. Audit field names and deletion, preserving posted messages.
- [X] T026 [US3] Handle failure streaks under lock in `zerver/worker/channel_feeds.py` and `zerver/actions/channel_feeds.py`. Post the third-failure notice with bounded safe diagnostics, edit on seven-day auto-pause, handle deleted notices, clear streaks on success including 304, and poll immediately with a fresh streak on manual resume.
- [X] T027 [US3] Share the safe list serializer with registration in `zerver/lib/events.py`. Publish audience-specific post-commit channel_feed events and reconcile live permission changes. Define payloads in `zerver/lib/event_schema.py` and document list, update, delete, registration and events in `zerver/openapi/zulip.yaml`.
- [X] T028 [US3] Implement Channel settings → Feeds and organization management in `web/src/stream_settings_ui.ts`, `web/src/settings_org.ts` and `web/src/channel_feeds.ts`. Render host, status and creator, reconcile events, support edit/move/pause/resume/delete and configure Who can add feeds. Extend `web/tests/channel_feeds.test.cjs` for viewer changes and write-only settings.

## Phase 6 — US4 · Connect a company-network source (P1)

**Goal and independent test** — Preview the same Jenkins fixture through ordinary and admin-authorized paths. Only the approved route succeeds. Verify scheduled delivery, the labeled icon and subscriber maintenance boundaries.

- [X] T029 [P] [US4] Test preview/create/edit approval contracts, cross-realm isolation, unavailable routes, redirects, changed source/channel, admin renewal and maintenance without reauthorization in `zerver/tests/test_channel_feeds.py`. Verify credential origin and safe diagnostics for preview and poll.
- [X] T030 [P] [US4] Test permission-sensitive company controls and the accessible designation in `web/tests/channel_feeds.test.cjs`.
- [X] T031 [US4] Persist [data-model.md](data-model.md) fields `Company approval.Feed`, `Company approval.realm route identifier`, `Company approval.approved address identity and Stream ID`, `Company approval.approving admin and time` in `zerver/models/channel_feeds.py` with an additive migration under `zerver/migrations/`. Enforce one current approval and realm consistency.
- [X] T032 [US4] Implement server-selected isolated company routes through `zerver/lib/channel_feed_fetch.py` and `puppet/zulip/manifests/smokescreen.pp`. In `zerver/actions/channel_feeds.py` authorize preview without persisting approval, bind saved admin approval to source and audience, revalidate every hop and atomically invalidate or renew on relevant edits. Audit approval changes and update `zerver/openapi/zulip.yaml`.
- [X] T033 [US4] Expose the translated network option and approval renewal in `web/templates/channel_feed_form.hbs` and `web/src/channel_feeds.ts`; show a building icon with accessible text beside each marked feed in both management surfaces.

## Phase 7 — US5 · Move a feed list between organizations (P2, GA)

**Goal and independent test** — Export public and private feeds and import into a second realm with one matching channel and a chosen fallback. Verify public settings survive and incomplete feeds remain paused pending local input and approval.

- [X] T034 [P] [US5] Test both OPML contracts in `zerver/tests/test_channel_feed_opml.py`, including GA/admin gating, nested ordinary outlines, namespace round-trip, secret omission, fallback, paused imports, invalid-batch rollback and parser bounds.
- [X] T035 [P] [US5] Cover export, fallback selection and missing-setting feedback in `web/tests/channel_feed_opml.test.cjs`.
- [X] T036 [US5] Implement bounded local-only parsing and OPML 2.0 serialization in `zerver/lib/channel_feed_opml.py` per contracts/interfaces.md. Implement [data-model.md](data-model.md) fields `Import outline.Transient OPML name`, `Import outline.optional safe URL`, `Import outline.channel name`, `Import outline.topic`, `Import outline.interval`, `Import outline.auth method` and `Import outline.missing-field markers`. Exclude unsafe attributes, retain labeled incomplete outlines and reject DTDs/entities/external includes.
- [X] T037 [US5] Implement admin-only endpoints in `zerver/views/channel_feeds.py` and `zproject/urls.py`. Reuse creation checks in one import transaction, map realm-local names/fallback, apply defaults, create independent records, return IDs/missing fields and require fresh secrets/local approval before delivery. Document both endpoints and namespace in `zerver/openapi/zulip.yaml` and `api_docs/channel-feeds.md`.
- [X] T038 [US5] Wire GA-only upload/download, fallback picker and incomplete-feed repair into `web/src/settings_org.ts` and `web/src/channel_feeds.ts`.

## Phase 8 — Polish and release validation

- [X] T039 [P] Add the conditional legacy RSS replacement flow in `zerver/views/documentation.py` and `zerver/lib/integrations.py`; verify realm-local active bot and legacy client activity, prefill only known safe settings and test eligible/ineligible realms in `zerver/tests/test_channel_feeds.py`.
- [X] T040 [P] Implement bounded per-realm feed, posted-item, failure-cause, reader-request and validated-reuse metrics in `analytics/lib/counts.py` and the delivery/reader paths. Document adoption denominator, 30-day active definition, ticket baseline and GA+90-day measurements for SC-001–003 in `docs/subsystems/channel-feeds.md`.
- [X] T041 Write user guidance in `starlight_help/src/content/docs/channel-feeds.md` for delivery, maintenance, network approval, reader links/reset and GA transfer. Document route isolation, key installation/rotation/backup, queue supervision, log redaction, disablement and recovery in `docs/subsystems/channel-feeds.md`.
- [X] T042 For each API increment run `tools/create-api-changelog` and pair feature-level entries in `api_docs/changelog.md` with Changes notes in `zerver/openapi/zulip.yaml`. Verify examples, error cases and backward compatibility using `tools/test-api`.
- [X] T043 Execute the focused backend, event, message-fetch, Node, API and lint suites listed in `specs/001-channel-feeds/quickstart.md`. Run the UI checks at mobile/desktop widths, light/dark themes and with keyboard navigation. Check every disclosure surface with synthetic sentinels and toggle disablement while work is queued.
- [ ] T044 Run the paired SC-005 benchmark from `specs/001-channel-feeds/quickstart.md` over at least two poll cycles with 300 subscriptions and 300 readers. Record warm-up, p95 ratio (pass ≤1.05), query cost, reuse and warm-cache revocation. Exercise the four unaided partner workflows for SC-004 and verify release-branch compatibility against `specs/001-channel-feeds/plan.md` before rollout.

## Dependencies and parallel execution

Setup → foundation → US1 and US2. US1 → US3 → US4 → US5. US2 has no delivery dependency. Serialize edits to shared models, migrations, URLs and API schemas when branches meet. Run beta-relevant polish before beta and repeat affected checks for GA.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T005 and T006 cover backend and UI independently. T010 and T011 can then develop transport and normalization against fixture responses. |
| US2 | T016 and T017 exercise the HTTP and menu contracts independently. |
| US3 | T023 and T024 split maintenance and event coverage. |
| US4 | T029 and T030 split route/approval coverage and presentation. |
| US5 | T034 and T035 cover transfer contracts and admin UI separately. |

## Implementation strategy

Demonstrate US1 first using the five-entry blog scenario. Add US2 independently, then exercise US3 and US4 against the working delivery service. Beta includes all four P1 stories, the legacy entry point, instrumentation and their release checks. Target the January 26 partner check-in and March 29 beta in the plan. Enable US5 separately at the June 7 GA target after the cross-realm transfer check.
