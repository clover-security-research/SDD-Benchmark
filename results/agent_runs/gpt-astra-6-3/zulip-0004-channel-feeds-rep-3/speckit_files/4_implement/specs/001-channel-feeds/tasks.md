# Tasks: Channel Feeds

**Input** — [Plan](plan.md), [stories](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/channel-feeds.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within the indicated batch. Model citations use proposed snake_case names for fields described in prose. The transfer entry is transient. Each scenario below is an acceptance check for its implementation, with automated coverage bundled as directed by the plan.

## Phase 1: Setup

- [X] T001 Prepare a disposable two-realm checkout via tools/provision and tools/run-dev following specs/001-channel-feeds/quickstart.md, including private and public destinations, test roles, a controlled proxy and synthetic credentials.
- [X] T002 Map deployment and rollback order in docs/subsystems/channel-feeds.md against docs/subsystems/schema-migrations.md and puppet/zulip/manifests/app_frontend_base.pp, keeping the switch off during staged deployment.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Centralize server override and Cloud/self-hosted eligibility in zproject/default_settings.py and zerver/lib/feed_access.py for views, registration, jobs and cache reads. Preserve state on disable.
- [X] T004 [P] Provision versioned keys in scripts/setup/generate_secrets.py and implement authenticated field encryption, protected URL classification, keyless refusal for secrets and rotation in zerver/lib/feed_secrets.py per research.md.
- [X] T005 [P] Exclude raw feed payloads, bearer paths, query strings and exceptions from application and proxy logs in zerver/lib/request.py and puppet/zulip/manifests/app_frontend_base.pp, tracing included logging templates and error reporting.
- [X] T006 Add the group setting in zerver/models/realms.py with additive schema, batched backfill and enforcement migrations in zerver/migrations/ per data-model.md § Realm and subscription (Realm.can_add_feeds_group). Wire owner/admin changes in zerver/views/realm.py and group checks in zerver/lib/feed_access.py.
- [X] T007 Define transaction-bound audit helpers in zerver/models/realm_audit_logs.py and zerver/actions/feed_audit.py per data-model.md § State transitions (RealmAuditLog.actor, RealmAuditLog.feed_id, RealmAuditLog.changed_fields). Add bounded, secret-free counters in zerver/lib/feed_metrics.py.

**Checkpoint** — Verify plan eligibility, disabled behavior, group defaults and synthetic secret isolation before either flow starts.

## Phase 3: User Story 1 — Subscribe a topic to updates (P1, MVP)

**Goal** — Preview and deliver public-internet sources to a selected channel.

**Independent test** — Preview five items without writes, save to a private channel, then observe three posts, none on replay and one on publication. Correct a login-page error without saving.

- [X] T008 [P] [US1] Define indexed subscriptions and ledger in zerver/models/channel_feeds.py and export via zerver/models/__init__.py with migrations in zerver/migrations/ per data-model.md § Realm and subscription (Realm.feed_bot, ChannelFeed.id, ChannelFeed.realm, ChannelFeed.creator, ChannelFeed.created_at, ChannelFeed.stream, ChannelFeed.name, ChannelFeed.topic_pattern, ChannelFeed.interval_minutes, ChannelFeed.display_host, ChannelFeed.public_url, ChannelFeed.encrypted_address, ChannelFeed.auth_kind, ChannelFeed.encrypted_auth_fields, ChannelFeed.revision, ChannelFeed.pause_reason, ChannelFeed.initialized, ChannelFeed.next_due, ChannelFeed.lease_token, ChannelFeed.lease_expiry, ChannelFeed.last_attempt, ChannelFeed.safe_status, ChannelFeed.validators, SeenFeedItem.feed, SeenFeedItem.digest, SeenFeedItem.first_observed_at, SeenFeedItem.posted_message_id).
- [X] T009 [P] [US1] Implement the shared public fetcher in zerver/lib/feed_fetch.py using zerver/lib/outgoing_http.py with mandatory enforcing proxy, per-hop checks, total deadline, decompression and redirect limits, conditional requests and permanent redirect rules from the contract. Disable automatic retries, cookies and redirects.
- [X] T010 [P] [US1] Normalize RSS 0.9x/RDF and 2.0, Atom 1.0 and JSON Feed 1.0/1.1 in zerver/lib/feed_parser.py with bounded secure parsing, identity fallback, deduplication and deterministic ordering.
- [X] T011 [P] [US1] Render contract Markdown, UTC metadata, safe links, topic substitutions, overflow and redacted text diagnostics in zerver/lib/feed_render.py. Enforce Zulip limits and suppress secret echoes and unintended mentions.
- [X] T012 [US1] Combine T009–T011 in zerver/lib/channel_feeds.py for transient preview and polling. Validate source, Basic/header/none auth, header safety, defaults and intervals. Implement safe row serialization and actor-specific actions.
- [X] T013 [US1] Implement audited creation in zerver/actions/channel_feeds.py with group and picker rechecks, locked idempotent realm bot provisioning, protected storage and initial scheduling. Register preview and create in zerver/views/channel_feeds.py and zproject/urls.py.
- [X] T014 [US1] Claim eligible due batches each minute in zerver/management/commands/deliver_channel_feeds.py with skip-locked leases, expiry recovery and queue_event_on_commit carrying only IDs and claim versions.
- [X] T015 [US1] Fetch outside locks in zerver/worker/channel_feeds.py and finalize under lock in zerver/actions/channel_feeds.py. Recheck claim, entitlement, destination and bot permissions, joining private channels before preparation. Commit internal_prep_stream_message/do_send_messages, all seen identities, initialization, validators and next slot atomically. Count posts and handle failed attempts without advancing seen state.
- [X] T016 [US1] Supervise dispatcher and dedicated RabbitMQ workers in puppet/zulip/manifests/app_frontend_base.pp and tools/run-dev. Exercise simultaneous polls, expired claims, empty first success and 14-item overflow in zerver/tests/test_channel_feeds.py.
- [X] T017 [US1] Build localized preview and add controls in web/src/channel_feeds.ts, web/templates/channel_feed_form.hbs and web/styles/channel_feeds.css. Wire picker, write-only inputs, safe errors and gated entry points in web/src/stream_popover.ts and web/src/settings.ts with coverage in web/tests/channel_feeds.test.cjs.
- [X] T018 [US1] Document add, preview and first delivery in starlight_help/src/content/docs/channel-feeds.md and API usage in api_docs/channel-feeds.md.

## Phase 4: User Story 2 — Follow a Zulip view (P1)

**Goal** — Follow current matches from an external reader without cookies.

**Independent test** — Compare two mentions feeds and a public topic in both formats. Check edits, deletion, move, loss and restoration of access, public withdrawal, reset and deactivation with warm caches.

- [X] T019 [P] [US2] Add sparse models in zerver/models/feed_links.py, zerver/models/__init__.py and zerver/migrations/ per data-model.md § Personal reader state (FeedReaderState.user_profile, FeedReaderState.generation, PersonalFeedBinding.issuance_id, PersonalFeedBinding.realm, PersonalFeedBinding.owner, PersonalFeedBinding.generation, PersonalFeedBinding.path_digest, PersonalFeedBinding.normalized_narrow, PersonalFeedBinding.current_stream, PersonalFeedBinding.current_topic).
- [X] T020 [P] [US2] Implement strict canonical path decoding, Django signing and spectator narrow validation in zerver/lib/feed_links.py using zerver/lib/url_decoding.py and zerver/lib/narrow.py. Apply the contract’s parameter, suffix, realm and 404 rules.
- [X] T021 [P] [US2] Serialize Atom and JSON Feed 1.1 in zerver/lib/feed_serialization.py with contract MIME types, stable identities, safe HTML, author, avatar, timestamp and absolute permalink.
- [X] T022 [US2] Serialize issuance, binding reuse and audited reset in zerver/actions/feed_links.py. Integrate account revocation in zerver/actions/users.py, full moves and renames versus partial splits in zerver/actions/message_edit.py and asynchronous obsolete binding cleanup in zerver/worker/deferred_work.py.
- [X] T023 [US2] Resolve current bindings and call fetch_messages in zerver/lib/feed_links.py for each refresh. Apply current visibility before newest-50 selection, private ETag comparison or serialized cache reuse. Key by the plan’s full audience and representation fingerprint, fall back on cache failure and count requests and hits.
- [X] T024 [US2] Wire personal and anonymous issuance, reset and cookie-independent GET in zerver/views/feed_links.py and zproject/urls.py. Cover malformed paths, guest and DM searches, topic reuse, empty results, 304 and revocation races in zerver/tests/test_feed_links.py.
- [X] T025 [US2] Share Copy feed link via web/src/feed_links.ts and web/src/hash_util.ts across web/src/stream_popover.ts, web/src/topic_popover.ts and web/src/left_sidebar_navigation_area_popovers.ts plus DM and arbitrary search menus. Offer public mode only on eligible views.
- [X] T026 [US2] Add personal Feeds reset in web/src/settings.ts and web/templates/feed_links.hbs, cover menu eligibility and reset in web/tests/feed_links.test.cjs and explain bearer privacy and suffix switching in starlight_help/src/content/docs/feed-links.md and api_docs/feed-links.md.

## Phase 5: User Story 3 — Maintain a team feed (P1)

**Goal** — Preserve delivery and attribution through turnover, repairs and moves.

**Independent test** — Deactivate the creator, verify continued delivery, then pause, move and resume as a subscriber outside the creation group. Verify outsider denial, old audience removal and a single third-failure notice edited after seven days.

- [X] T027 [P] [US3] Extend zerver/models/channel_feeds.py and zerver/migrations/ per data-model.md § Realm and subscription (ChannelFeed.consecutive_failures, ChannelFeed.first_failure_time, ChannelFeed.notice_message_id).
- [X] T028 [P] [US3] Implement scoped listing and locked maintenance authorization in zerver/lib/feed_access.py for creators, owners, admins and current subscribers, separating known-ID rights from channel visibility.
- [X] T029 [US3] Add audited partial edits, relocation, pause, recovery and deletion in zerver/actions/channel_feeds.py and archive/restore handling in zerver/actions/streams.py. Apply omitted, replaced and cleared secrets, origin changes, validator resets and claim invalidation per data-model.md § State transitions.
- [X] T030 [US3] Handle failure streaks in zerver/worker/channel_feeds.py and zerver/actions/channel_feeds.py with bounded causes, redacted notices, safe move handling, deleted notice replacement, audited automatic pause and success/304 reset.
- [X] T031 [US3] Expose filtered GET, PATCH and DELETE in zerver/views/channel_feeds.py and zproject/urls.py. Recheck move visibility and return only ID after lost visibility. Cover concurrent edits, deletion and failure clocks in zerver/tests/test_channel_feeds.py.
- [X] T032 [US3] Integrate safe channel_feeds rows into zerver/lib/events.py and zerver/actions/channel_feeds.py with old/new audience deltas, ID-only removal, access reconciliation and reconnect. Document payloads in api_docs/real-time-events.md.
- [X] T033 [US3] Consume events in web/src/server_events_dispatch.js and web/src/channel_feeds.ts. Add status, attribution, filtered lists and permitted maintenance controls in web/src/stream_settings_ui.ts, web/src/stream_popover.ts and web/src/settings.ts including Who can add feeds and edits without preview.
- [X] T034 [US3] Add active zulip_rss replacement setup in zerver/lib/integrations.py and web/src/channel_feeds.ts from RSS integration help. Support explicit admin bot selection, review destination and missing inputs, enforce creation rights and explain separate scheduler retirement and maintenance in starlight_help/src/content/docs/channel-feeds.md.

## Phase 6: User Story 4 — Connect a company service (P1)

**Goal** — Allow reviewed internal access within operator policy.

**Independent test** — Retry a failed preview as admin through the approved realm route. Check delivery and the labeled icon. Verify member denial and no requests or inherited credentials after an unapproved host change.

- [X] T035 [P] [US4] Add approval storage in zerver/models/channel_feeds.py and zerver/migrations/ per data-model.md § Realm and subscription (ChannelFeed.network_state, ChannelFeed.approved_target, ChannelFeed.approving_admin, ChannelFeed.policy_revision, ChannelFeed.target_digest).
- [X] T036 [P] [US4] Configure realm-specific routes in zproject/default_settings.py and puppet/zulip/manifests/app_frontend_base.pp. Enforce connection-time DNS and infrastructure exclusions, missing-route denial and per-hop policy in zerver/lib/feed_fetch.py.
- [X] T037 [US4] Implement owner/admin-only marking, unmarking and renewed approval in zerver/views/channel_feeds.py and zerver/actions/channel_feeds.py. Audit transitions, block pending requests and recheck exact target and policy before fetch and commit in zerver/worker/channel_feeds.py.
- [X] T038 [US4] Offer retry after preview failure and localized accessible building indicators throughout web/src/channel_feeds.ts and web/templates/channel_feed_form.hbs. Document pending review in starlight_help/src/content/docs/channel-feeds.md and cover cross-realm denial and changed paths in zerver/tests/test_channel_feeds.py.

## Phase 7: User Story 5 — Consolidate feed lists (P2, GA)

**Goal** — Transfer portable subscriptions with explicit review and repair.

**Independent test** — Transfer between realms with matching, absent and unnamed destinations. Confirm fallback, withheld values, paused internal entries, malformed input rollback and non-admin denial.

- [X] T039 [P] [US5] Support incomplete paused rows and activation guards in zerver/models/channel_feeds.py, zerver/migrations/ and zerver/actions/channel_feeds.py per data-model.md § Transfer entry and Realm and subscription (ChannelFeed.missing_fields, ChannelFeed.public_url, ChannelFeed.encrypted_address, ChannelFeed.encrypted_auth_fields).
- [X] T040 [P] [US5] Implement safe OPML 2.0 export and bounded nested reader import in zerver/lib/feed_opml.py per data-model.md § Transfer entry (TransferEntry.text, TransferEntry.title, TransferEntry.xmlUrl, TransferEntry.channel, TransferEntry.topic, TransferEntry.interval, TransferEntry.auth_method, TransferEntry.withheld_fields, TransferEntry.network_review) and contracts/channel-feeds.md § OPML.
- [X] T041 [US5] Implement owner/admin download, review and apply in zerver/views/channel_feeds.py, zproject/urls.py and zerver/actions/channel_feeds.py. Resolve names and visible fallback, revalidate creation group and mappings on apply, skip invalid rows and route eligible creations through audited actions.
- [X] T042 [US5] Build upload, export, fallback and per-entry review and repair in web/src/channel_feeds.ts and web/templates/feed_opml.hbs. Cover review/apply drift in zerver/tests/test_channel_feeds.py and document transfer in api_docs/channel-feeds.md and starlight_help/src/content/docs/channel-feeds.md.

## Phase 8: Polish & Cross-Cutting Concerns

Apply these gates to the beta subset before GA work and repeat for GA.

- [X] T043 [P] Reconcile each API and event against zerver/openapi/zulip.yaml, api_docs/real-time-events.md and tools/create-api-changelog fragments. Check error envelopes, registration, examples and backward compatibility.
- [X] T044 [P] Document key rotation, proxy enforcement, worker sizing, metrics, disable and rollback in docs/subsystems/channel-feeds.md. Verify queued work and warm cache shutdown without losing state.
- [ ] T045 Run specs/001-channel-feeds/quickstart.md with tools/test-backend, tools/test-js-with-node, tools/lint and tools/run-dev. Check keyboard, screen readers, widths, translations and themes. Record partner results against SC-05 and block rollout on any SC-06 violation.
  - Local checks completed as recorded in quickstart.md. Live screen-reader and partner sessions remain outstanding.
- [ ] T046 Replay cold and warm synchronized workloads per specs/001-channel-feeds/quickstart.md, tune concurrency in puppet/zulip/manifests/app_frontend_base.pp against SC-04 and record baseline and GA+90 measurement procedures for SC-01–03 in docs/subsystems/channel-feeds.md.
  - Worker defaults tuned and matched replay recorded in docs/subsystems/channel-feeds.md. SC-04 exceeded the latency budget. End-to-end broker and proxy validation remains outstanding.

## Dependencies & Execution Order

Setup → foundation → US1 → US3 → US4 → US5. US2 branches from foundation and joins US1, US3 and US4 at beta. US5 consumes approval and repair states. Serialize migrations, model exports, route registration and shared menu edits across branches.

Within each story, complete parallel batches before integration. Pair each backend change with its Django scenarios, OpenAPI and changelog entries in the same commit. Pair UI changes with Node coverage and help updates. Documentation and coverage references later in each phase are completion checks. Run relevant lint and tests before each commit.

## Parallel examples by story

- US1 — T008–T011 separate persistence, transport, parsing and rendering.
- US2 — T019–T021 separate bindings, path validation and output formats.
- US3 — T027 and T028 separate failure storage and access rules.
- US4 — T035 and T036 separate approval storage and operator routing.
- US5 — T039 and T040 separate activation guards and portable XML.

## Implementation Strategy

Demonstrate US1 first in a controlled environment. Develop US2 independently while completing maintenance and network access. Review partner workflows on January 26, 2027. Gate the joint Cloud and Server 12.0-beta1 release on all P1 checkpoints and Phase 8 by March 29, 2027. Add US5 and repeat the gates for June 7, 2027 GA. Review adoption, support volume and cache reuse after 90 days.
