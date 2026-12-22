---
description: "Implementation tasks for Report Dashboards"
---

# Tasks for Report Dashboards

Design inputs are [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [dashboard.md](contracts/dashboard.md), and [quickstart.md](quickstart.md). Test tasks implement the specification’s acceptance scenarios and measurable outcomes using the suites in the plan. Paths are repository-relative. [P] identifies independent work within a phase. [US1] through [US5] identify story ownership.

## Phase 1 — Setup

- [ ] T001 Verify the existing plugin baseline with `bin/rspec plugins/discourse-data-explorer/spec/system/reports_spec.rb` and `bin/qunit plugins/discourse-data-explorer/test/javascripts/acceptance/run-query-test.js` in the environment described in `specs/001-report-dashboards/quickstart.md`.
- [ ] T002 Add the off-by-default dashboard flag, tile and external-recipient caps, and setting descriptions in `plugins/discourse-data-explorer/config/settings.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml` (FR-001, FR-003, FR-007).

## Phase 2 — Foundational prerequisites

- [ ] T003 Load the migration skill and add an additive migration in `plugins/discourse-data-explorer/db/migrate/` for unique group dashboards, membership designations and admin approval on the existing query-group join. Apply `data-model.md` definitions for `Dashboard.group`, `Dashboard.layout version`, `Manager designation.group membership`, `Manager designation.granting user`, `External report approval.boolean or timestamp on the existing query-group join` and `External report approval.approving admin`.
- [ ] T004 Wire first-write dashboard persistence, designation lifecycle and approval ownership in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_dashboard.rb`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_dashboard_manager.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/query_group.rb` using T003.
- [ ] T005 Implement the shared feature, viewer, manager, designation and destination/external eligibility policy in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_policy.rb` and register its integration in `plugins/discourse-data-explorer/plugin.rb`. Check admin, owner and current membership dynamically, enforce an active destination share even for admins and expose shared predicates for stored results and grants (FR-001, FR-002, FR-004, FR-012).

## Phase 3 — US1 Build and view a team dashboard (P1)

**Goal** — Publish an ordered dashboard of saved views for group members.

**Independent test** — An owner designates a manager who publishes and reorders tiles. Members see Dashboard by default, read stored results and can still use List and run reports manually. Verify cross-group-only reports and member mutations are denied.

### Tests

- [ ] T006 [P] [US1] Cover Group Reports JSON, picker, tile CRUD/layout, managers, external approval, refresh and CSV contracts in `plugins/discourse-data-explorer/spec/requests/report_dashboards_spec.rb`, including scoped IDs, versions, parameters, role changes and the disabled flag.
- [ ] T007 [P] [US1] Cover refresh claiming, cooldown, site quota, disabled/unauthorized work, concurrent claims, failure and revision changes in `plugins/discourse-data-explorer/spec/jobs/report_tile_refresh_spec.rb`.
- [ ] T008 [P] [US1] Cover Dashboard/List navigation, editor, reorder/resize, result states and read-only member behavior in `plugins/discourse-data-explorer/test/javascripts/acceptance/report-dashboard-test.js`.

### Implementation

- [ ] T009 [US1] Add tile/snapshot persistence in `plugins/discourse-data-explorer/db/migrate/`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_tile.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_tile_snapshot.rb`. Apply `data-model.md` definitions for `Tile.dashboard`, `Tile.query`, `Tile.original creator`, `Tile.last saver`, `Tile.title`, `Tile.normalized parameter map`, `Tile.visualization`, `Tile.size`, `Tile.position`, `Tile.execution configuration version`, `Tile.next refresh due`, `Tile.manual-request timestamp`, `Tile.refresh lease`, `Tile.latest attempt status`, `Tile snapshot.tile`, `Tile snapshot.configuration version`, `Tile snapshot.query revision`, `Tile snapshot.captured time`, `Tile snapshot.column/type descriptors`, `Tile snapshot.bounded rows` and `Tile snapshot.truncation flag`.
- [ ] T010 [US1] Implement tile mutations, parameter casting/requiredness, versioned layout, manager designation and admin-only external approval in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/save_report_tile.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_report_dashboard_layout.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/change_report_dashboard_manager.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/set_external_report_approval.rb`. Enforce caps/ordering under the dashboard lock and separate execution changes from display edits. Reuse existing share controls in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/query-groups.gjs`.
- [ ] T011 [P] [US1] Build shared dispatch, manual admission and refresh execution in `plugins/discourse-data-explorer/lib/discourse_data_explorer/report_tile_refresh.rb`, `plugins/discourse-data-explorer/app/jobs/scheduled/dispatch_report_tile_refreshes.rb` and `plugins/discourse-data-explorer/app/jobs/regular/refresh_report_tile.rb`. Claim oldest work with recoverable leases under the site quota, stagger work, run the read-only typed runner outside the lock as last saver and publish only for the matching revision and eligible claim.
- [ ] T012 [P] [US1] Implement batched snapshot lookup, state/freshness, viewer-safe typed relation projection and CSV in `plugins/discourse-data-explorer/lib/discourse_data_explorer/report_snapshot_projection.rb` and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/report_dashboard_serializer.rb`. Provide a reusable external projection, recheck original creator and last saver, suppress old revisions and preserve eligible same-version results on failure.
- [ ] T013 [US1] Wire dashboard read, picker, tile CRUD/layout, manual refresh, member CSV, designation and admin approval into `plugins/discourse-data-explorer/config/routes.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_dashboards_controller.rb` using the contract’s paths, statuses, CSRF and error rules. Keep fixed paths ahead of report IDs. Partition the picker by destination eligibility with admin-share guidance.
- [ ] T014 [US1] Add Dashboard/List navigation, translated editor, accessible ordering, all tile sizes and visualizations, refresh and result states in `plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/index.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/dashboard.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/list.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`, `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard.gjs`, `plugins/discourse-data-explorer/assets/stylesheets/explorer.scss` and `plugins/discourse-data-explorer/config/locales/client.en.yml`. Reuse Data Explorer parameter/chart/result components and UI kit/FormKit, handle incompatible series, and keep existing report detail/manual run URLs.

## Phase 4 — US2 Receive scheduled reports (P2)

**Goal** — Deliver eligible stored results on local schedules and give recipients control of their own delivery.

**Independent test** — Advance a weekday Madrid tile PM and a monthly dashboard email to their due times. Verify formats, order and freshness. Open a rewritten recipient URL and submit a scoped change. Verify the GET is inert.

### Tests

- [ ] T015 [P] [US2] Cover scheduling and recipient-management contracts, authorization, rewritten links, inert GET, cap, duplicates and inviter loss in `plugins/discourse-data-explorer/spec/requests/report_subscriptions_spec.rb`.
- [ ] T016 [P] [US2] Cover timezones and DST, stale refresh/grace, ordered omissions, empty handling, PM atomicity, CSV reauthorization and SMTP retry outcomes in `plugins/discourse-data-explorer/spec/jobs/report_subscription_delivery_spec.rb`.

### Implementation

- [ ] T017 [US2] Add scheduling persistence in `plugins/discourse-data-explorer/db/migrate/` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_subscription.rb`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_subscription_recipient.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_delivery_occurrence.rb`. Apply `data-model.md` definitions for `Subscription.dashboard`, `Subscription.optional tile`, `Subscription.creator`, `Subscription.self/manager kind`, `Subscription.frequency`, `Subscription.weekday`, `Subscription.IANA timezone`, `Subscription.base local time`, `Subscription.default format`, `Subscription.skip-empty`, `Subscription.retired timestamp`, `Recipient.subscription`, `Recipient.user or normalized external email`, `Recipient.inviter recipient`, `Recipient.state`, `Recipient.optional format/time overrides`, `Recipient.UTC next due`, `Recipient.token digest`, `Recipient.encrypted reusable token`, `Delivery occurrence.recipient`, `Delivery occurrence.scheduled UTC instant`, `Delivery occurrence.dispatch status and lease`, `Delivery occurrence.channel`, `Delivery occurrence.message reference`, `Delivery occurrence.attempt timestamps` and `Delivery occurrence.included tile references/revisions for protected PM CSV`.
- [ ] T018 [P] [US2] Calculate next occurrences with TZInfo in `plugins/discourse-data-explorer/lib/discourse_data_explorer/report_subscription_schedule.rb`, including Monday–Friday, selected weekly day, monthly day 1, recipient time overrides and first-valid/first-occurrence DST rules.
- [ ] T019 [US2] Implement member/manager lifecycle, stable high-entropy recipient credentials and explicit recipient operations in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/save_report_subscription.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_report_recipient.rb` and `plugins/discourse-data-explorer/lib/discourse_data_explorer/report_subscription_policy.rb`. Check active group membership, creator authority, channel approval and inviter lineage at use time and enforce recipient uniqueness and cap under lock.
- [ ] T020 [US2] Implement due dispatch and channel delivery in `plugins/discourse-data-explorer/app/jobs/scheduled/dispatch_report_subscriptions.rb`, `plugins/discourse-data-explorer/app/jobs/regular/deliver_report_subscription.rb`, `plugins/discourse-data-explorer/lib/discourse_data_explorer/report_subscription_delivery.rb` and `plugins/discourse-data-explorer/app/mailers/discourse_data_explorer/report_subscription_mailer.rb`. Sweep at least every five minutes, use US1 refresh admission with the 15-minute stale threshold and five-minute grace, recheck on send and reserve a unique occurrence. Keep PM creation atomic with the delivery record, attach CSV for email, and use stable Message-ID with retries for confirmed pre-send failures and no automatic replay of ambiguous handoffs. Implement contract formatting and record outcomes by channel.
- [ ] T021 [US2] Add scheduling, recipient management and protected PM CSV endpoints in `plugins/discourse-data-explorer/config/routes.rb`, `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_subscriptions_controller.rb` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/report_subscriptions/manage.html.erb`. Use recipient-scoped CSRF-protected forms and live per-tile/revision checks for PM artifacts. Apply no-store and token-safe referrer policy.
- [ ] T022 [US2] Integrate subscription list, creation/removal and format/schedule controls in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-subscriptions.gjs`, `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard.gjs` and `plugins/discourse-data-explorer/config/locales/client.en.yml`.

## Phase 5 — US3 Publish a tile through a share link (P3)

**Goal** — Issue revocable tile URLs for signed-out viewers.

**Independent test** — Open a share and CSV signed out, rename/reorder the tile, and verify the same link works until expiry, revocation or loss of authority. Restored authority requires a new grant.

### Tests

- [ ] T023 [P] [US3] Cover share management and external HTML/CSV contracts, authorized view counting, projection and revoke/restore in `plugins/discourse-data-explorer/spec/requests/report_shares_spec.rb`.
- [ ] T024 [P] [US3] Cover issuing, copying and revoking individual links in `plugins/discourse-data-explorer/test/javascripts/acceptance/report-sharing-test.js`.

### Implementation

- [ ] T025 [US3] Add digest-backed grants and issuing/revocation in `plugins/discourse-data-explorer/db/migrate/`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_share_grant.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_report_share.rb`. Apply `data-model.md` definitions for `Share grant.tile`, `Share grant.creator`, `Share grant.token digest`, `Share grant.expires/revoked timestamps` and `Share grant.successful view count`. Support 7/30/90 days (default 90) and Never.
- [ ] T026 [US3] Add reusable grant retirement in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_grant_retirement.rb` and hook affected writes via `plugins/discourse-data-explorer/plugin.rb`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/query_group.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/set_external_report_approval.rb`. Cover membership/ownership, designation and admin role loss, share/approval removal and tile retirement. Keep live policy checks on reads and background work.
- [ ] T027 [US3] Implement share management and signed-out HTML/CSV in `plugins/discourse-data-explorer/config/routes.rb`, `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_shares_controller.rb` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/report_shares/show.html.erb`. Use the external projection, live scoped grant checks, no-store and token-safe referrers. Keep public credentials out of list responses and count only successful page views.
- [ ] T028 [US3] Add the translated Sharing panel and per-link controls in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-sharing.gjs`, `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard.gjs` and `plugins/discourse-data-explorer/config/locales/client.en.yml`.

## Phase 6 — US4 Display a tile on an intranet (P3)

**Goal** — Present an externally approved tile inside an allowed intranet frame.

**Independent test** — Load the snippet signed out from an allowed page in both schemes and check Open in Discourse as a signed-in member. Verify unlisted hosts, forbidden paths, missing context, direct visits and disabled embeds are denied.

### Tests

- [ ] T029 [P] [US4] Cover embed mutation and document contracts, live host/path policy, iframe evidence, CSP, disablement and authority loss in `plugins/discourse-data-explorer/spec/requests/report_embeds_spec.rb`.
- [ ] T030 [P] [US4] Verify allowed and denied framing in a real browser in `plugins/discourse-data-explorer/spec/system/report_embeds_spec.rb`.

### Implementation

- [ ] T031 [US4] Persist the embed grant and enable/disable it through `plugins/discourse-data-explorer/db/migrate/`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_embed_grant.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_report_embed.rb` and `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_grant_retirement.rb`. Apply `data-model.md` definitions for `Embed grant.tile`, `Embed grant.enabling manager` and `Embed grant.enabled/revoked timestamps`. Retire grants on authority loss and require explicit re-enablement.
- [ ] T032 [US4] Implement embed mutation and anonymous document routes in `plugins/discourse-data-explorer/config/routes.rb`, `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_embeds_controller.rb` and `plugins/discourse-data-explorer/app/views/discourse_data_explorer/report_embeds/show.html.erb`. Require iframe Fetch Metadata and a browser Referer matched by EmbeddableHost host/path policy. Set response frame ancestors to the validated origin while retaining normal CSP directives. Use external projection, no-store, bounded scheme values and a membership-gated Open in Discourse link.
- [ ] T033 [US4] Add enable/disable and copyable snippet controls with explicit referrer policy and scheme selection in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-sharing.gjs` and `plugins/discourse-data-explorer/config/locales/client.en.yml`.

## Phase 7 — US5 Move a dashboard between sites (P3)

**Goal** — Preview and atomically replace a dashboard from a versioned transfer file.

**Independent test** — Export from staging and import into a destination with matching shared reports. Verify configuration round-trips, old tile grants and subscriptions retire and dashboard subscriptions follow the replacement. Reject a bad tile without changing the existing dashboard.

### Tests

- [ ] T034 [P] [US5] Cover export, preview and confirm contracts, manager/admin differences, exact/ambiguous matches, malformed layouts, parameter failures, version conflicts and rollback in `plugins/discourse-data-explorer/spec/requests/report_dashboard_transfers_spec.rb`.
- [ ] T035 [P] [US5] Cover preview tile errors and confirmation before replacement in `plugins/discourse-data-explorer/test/javascripts/acceptance/report-dashboard-transfer-test.js`.

### Implementation

- [ ] T036 [US5] Implement the version 1 codec, deterministic definition digest, export and preview in `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_transfer_file.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_report_dashboard_import.rb`. Apply `data-model.md` definitions for `Dashboard export.file-only schema version`, `Dashboard export.provenance`, `Dashboard export.tile references`, `Dashboard export.order` and `Dashboard export.query match descriptors`. Enforce the transfer contract and per-tile validation, authorize definition disclosure for admins only and preserve site-local publication policy.
- [ ] T037 [US5] Confirm the same file under a dashboard lock and version check in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/replace_report_dashboard.rb`. Revalidate everything, reuse admin report creation/sharing for missing definitions with importer attribution and imported-dashboard tagging, replace with fresh tile IDs, retire old tile dependents, preserve dashboard subscriptions and enqueue refresh after commit.
- [ ] T038 [US5] Expose download, preview and confirm in `plugins/discourse-data-explorer/config/routes.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_dashboard_transfers_controller.rb`, including localized named-tile errors and conflict responses.
- [ ] T039 [US5] Add transfer controls and explicit full replacement confirmation in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard-transfer.gjs`, `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard.gjs` and `plugins/discourse-data-explorer/config/locales/client.en.yml`.

## Phase 8 — Cross-cutting verification and rollout

- [ ] T040 Implement attributed tile/subscription/share lifecycle, embed and import history via `plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_activity.rb`, `app/services/group_action_logger.rb` and `app/models/group_history.rb`, wiring the write services from US1–US5. Use a minimal generic registration surface if required and preserve translated labels and filters. Exclude addresses, report data and secrets (FR-015).
- [ ] T041 [P] Instrument weekly unique viewers per group, dashboard read latency and comparable report-run counts for displacement analysis in `plugins/discourse-data-explorer/lib/discourse_data_explorer/statistics.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_dashboards_controller.rb` without recording report data, recipient addresses or credentials.
- [ ] T042 Verify FR-001 and SC-001/005/006 using `specs/001-report-dashboards/quickstart.md`. Run the plugin RSpec/QUnit suites, exercise queued work across disable/re-enable, legacy PM automation, revocation/restore, activity and transfer rollback. Measure 12-tile p95 under representative beta load and trace zero read-triggered SQL report runs. Run `bin/lint --fix` on the changed implementation files.
- [ ] T043 Record or coordinate rollout and measurement in `specs/001-report-dashboards/quickstart.md` for the four design partners and the 3.7 GA target in FR-016. Capture first-attempt completion and comparable pre-beta/beta run counts and support hours for SC-002–004.

## Dependencies and execution order

- Setup → Foundation → US1. Within US1, T011 and T012 can run together after T009–T010. Both feed T013–T014.
- US2 builds on US1’s policy, snapshots and refresh path. T018 can begin alongside T017. T019 follows both, T020–T022 follow in order.
- US3 builds on US1 and provides grant retirement and the Sharing panel for US4. US2 and US3 can overlap after US1, coordinating edits to routes, translations and the dashboard component.
- US5 builds on US1. Complete T037 against the subscription and external grant implementations so replacement can retire the old dependencies. The codec and preview can proceed once US1 is ready.
- Cross-cutting integration follows US1–US5. T040 and T041 can run together. Complete T042 before rollout validation.

## Parallel examples

| Story | Independent work |
| --- | --- |
| US1 | T006 request specs, T007 job specs and T008 browser acceptance. T011 refresh and T012 projection after their shared prerequisites. |
| US2 | T015 request specs and T016 delivery job specs. T018 recurrence logic alongside T017 persistence. |
| US3 | T023 share contracts and T024 Sharing browser coverage. |
| US4 | T029 request gating and T030 browser framing coverage. |
| US5 | T034 transfer contracts and T035 browser preview and confirmation coverage. |

## Implementation strategy

Complete setup and foundation, then deliver US1 as the MVP with its independent check. Add subscriptions and shares, then embed controls and portability. Run each story’s checks against its documented prerequisites and finish with cross-surface verification before partner rollout.
