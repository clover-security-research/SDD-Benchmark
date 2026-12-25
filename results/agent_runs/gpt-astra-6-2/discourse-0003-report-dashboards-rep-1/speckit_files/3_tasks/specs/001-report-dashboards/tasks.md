---
description: "Implementation tasks for Report Dashboards in Data Explorer"
---

# Tasks: Report Dashboards

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

All implementation paths below are relative to `plugins/discourse-data-explorer/`. Model citations use the entity and field descriptions in the data model, which describes fields in prose. Each story ends with an acceptance check. Use the plan's plugin RSpec and QUnit suites for verification.

## Phase 1: Setup

- [ ] T001 Register the three settings and defaults from the plan in `config/settings.yml`, expose the dashboard switch to the group UI, and add admin descriptions in `config/locales/server.en.yml`.
- [ ] T002 Establish the pre-enablement baseline in the existing group manual-run action in `app/controllers/discourse_data_explorer/queries_controller.rb` and the plugin metrics adapter in `lib/discourse_data_explorer/dashboard_metrics.rb`. Count successful manual group runs separately from background runs. Follow [data-model.md](data-model.md) for Activity and measurement.daily group/report manual-run counts.

## Phase 2: Foundational prerequisites

- [ ] T003 Create the shared tenant schema in `db/migrate/20261224000100_create_data_explorer_dashboards.rb` and corresponding models in `app/models/discourse_data_explorer/dashboard.rb`, `manager_designation.rb`, `tile.rb` and `tile_result.rb` in that directory. Implement relationships, uniqueness, layout locking and due-work indexes from [data-model.md](data-model.md): Dashboard.group ID, Dashboard.layout revision, Dashboard.timestamps, Manager designation.group/member, Manager designation.granting owner/admin, Manager designation.grant time, Tile.dashboard, Tile.query, Tile.responsible actor, Tile.generation, Tile.title, Tile.typed saved values, Tile.view, Tile.width/height, Tile.grid x/y, Tile result.tile, Tile result.input generation, Tile result.effective query version, Tile result.authority generation, Tile result.columns/types, Tile result.rows, Tile result.success timestamp, Tile result.attempt time, Tile result.status, Tile result.error category, Tile result.next eligibility and Tile result.lease.
- [ ] T004 Extend report declarations and typed validation in `app/models/discourse_data_explorer/query.rb` and the existing admin query editor to let admins maintain allowed values. Resolve built-in definitions, reserved parameters and effective execution versions. Follow [data-model.md](data-model.md) for Existing Query and QueryGroup.visible definition, Existing Query and QueryGroup.unique destination grant, Existing Query and QueryGroup.execution version and Existing Query and QueryGroup.allowed values.
- [ ] T005 Register live Guardian checks and durable invalidation in `plugin.rb` and `lib/discourse_data_explorer/dashboard_authority.rb`. Gate on both settings, visible destination share, explicit membership and effective management role as appropriate. Observe all membership, ownership, designation, admin, query and share write paths. Advance authority/input generations transactionally, handle last-share loss, require adoption after authority loss and prevent regrant from restoring withdrawn grants or results.
- [ ] T006 Build the shared snapshot reader in `lib/discourse_data_explorer/dashboard_projection.rb`. Batch current-generation previews and live audience-specific object visibility checks for user/topic/post/badge/group references. Supply cards only where visible, redact restricted IDs, names, excerpts and links from every representation, and load full projected rows only when needed.
- [ ] T007 Implement group history attribution in `lib/discourse_data_explorer/dashboard_activity.rb` and register localized events in `config/locales/server.en.yml`. Apply [data-model.md](data-model.md) Activity and measurement.event type, Activity and measurement.actor, Activity and measurement.target and Activity and measurement.safe summary, including distinct signed-out recipient attribution.

## Phase 3: US1 — Read and arrange a team dashboard (P1, MVP)

**Goal** — Managers arrange reports once and members read current results without running SQL.

- [ ] T008 [P] [US1] Implement transactional manager designation, tile CRUD/adoption and layout replacement in `app/services/discourse_data_explorer/update_dashboard.rb`. Check expected revision, complete distinct layout references, bounds, overlap, parameters, destination share and live capacity under lock. Transfer responsibility on edit, invalidate changed inputs/context and record creation/removal.
- [ ] T009 [P] [US1] Implement the quarter-hour site-scoped dispatcher in `app/jobs/scheduled/dispatch_dashboard_refreshes.rb` and worker in `app/jobs/regular/refresh_dashboard_tile.rb`. Atomically lease up to 200, stagger pending then oldest work fairly with retry backoff, coalesce competing requests, run the typed read-only runner as responsible actor outside the write transaction, and publish conditionally after rechecking authority and versions. Preserve eligible prior success and age on failure.
- [ ] T010 [US1] Register literal dashboard routes before query IDs in `config/routes.rb` and implement the group read, picker, manager, tile, layout and refresh contracts in `app/controllers/discourse_data_explorer/dashboards_controller.rb`. Lazily resolve eligible dashboards, scope nested IDs, omit privileged fields and enforce CSRF, revision and field errors. Return 202 on queued refresh and 429 with Retry-After on a second request within one minute per tile.
- [ ] T011 [US1] Extend `assets/javascripts/discourse/routes/group/reports/index.js` and `assets/javascripts/discourse/templates/group/reports/index.gjs` with eligible Dashboard landing and persistent List navigation. Render ordered responsive tiles, pending/error/age states, cards, numbers and charts with the shape mappings and table fallback in the contract. Preserve existing manual runs and recurring automations.
- [ ] T012 [US1] Add translated FormKit manager designation, grouped picker, tile edit/adopt/remove/refresh controls and keyboard sizing/reordering in `assets/javascripts/discourse/components/dashboard-editor.gjs` and `config/locales/client.en.yml`. Indicate missing group shares, gate editing by capability, surface conflicts and reload the committed layout.

**Independent check** — Arrange three Support reports with saved inputs, delegate and remove a manager, refresh, and reload as a member. Verify layout, views, ages, List access and zero report executions on open.

## Phase 4: US2 — Receive and manage scheduled results (P2)

**Goal** — Deliver fresh results on a local schedule and let each recipient control their own copy.

- [ ] T013 [P] [US2] Create subscription, recipient and occurrence tables and models starting in `db/migrate/20261224000200_create_dashboard_subscriptions.rb` and `app/models/discourse_data_explorer/subscription.rb`. Implement [data-model.md](data-model.md) Subscription.group/dashboard, Subscription.optional tile, Subscription.initiating account, Subscription.self/team authority, Subscription.cadence, Subscription.weekday or day of month, Subscription.local clock, Subscription.IANA zone, Subscription.format, Subscription.skip-empty, Recipient.subscription, Recipient.normalized destination identity, Recipient.account ID, Recipient.origin, Recipient.originating grant, Recipient.inviter, Recipient.personal time/format overrides, Recipient.state, Recipient.next_due_at, Recipient.random credential digest, Recipient.protected recoverable token, Delivery occurrence.subscription/recipient/local scheduled date, Delivery occurrence.UTC due time, Delivery occurrence.attempt state, Delivery occurrence.snapshot generations and Delivery occurrence.PM/post or mail dispatch identifier, including uniqueness and due indexes.
- [ ] T014 [P] [US2] Implement local occurrence calculation in `lib/discourse_data_explorer/dashboard_schedule.rb` for daily, weekday, weekly and monthly delivery, personal overrides, short months, skipped times and repeated hours per spec.
- [ ] T015 [US2] Implement group-scoped create/delete and recipient mutations in `app/services/discourse_data_explorer/manage_subscription.rb` and `app/controllers/discourse_data_explorer/subscriptions_controller.rb`. Resolve account aliases, require current membership for account destinations, lock quota and deduplication, track colleague lineage through revocation, and audit subscription creation/removal.
- [ ] T016 [US2] Implement signed-out recipient management in `app/controllers/discourse_data_explorer/subscription_preferences_controller.rb` and `app/views/discourse_data_explorer/subscription_preferences/show.html.erb`. Keep stable recipient-only path credentials private and redact logs. GET/HEAD and rewritten previews are inert. CSRF-protected actions change personal time/format, pause/resume, unsubscribe and add colleagues with separate links.
- [ ] T017 [US2] Wire group and recipient endpoints in `config/routes.rb` and localized dashboard/tile subscription forms in `assets/javascripts/discourse/components/dashboard-subscription-form.gjs`. Expose self or team targeting by capability and all schedule, output and empty-result options.
- [ ] T018 [US2] Implement five-minute claiming and retry coordination in `app/jobs/scheduled/dispatch_dashboard_deliveries.rb` and `app/jobs/regular/deliver_dashboard_occurrence.rb`. Resolve live ordered targets, refresh stale results over 15 minutes old, defer failed freshness barriers, suppress no eligible tiles, and distinguish empty rows from numeric zero. Lock occurrence identity and recheck the entire authority chain immediately before dispatch.
- [ ] T019 [US2] Implement recipient-specific rendering and transport in `lib/discourse_data_explorer/dashboard_delivery.rb` and protected PM download handling in `app/controllers/discourse_data_explorer/dashboard_attachments_controller.rb`. Use the contracted subject, local date, age, 100-row tables, full projected CSV per tile and personal footer. Send system PMs or logged MIME email, reauthorize future PM downloads, persist transport identifiers and reconcile ambiguous handoffs before retry.

**Independent check** — Exercise a Madrid weekday PM and a monthly five-address pack, repeat the due scan, add a colleague via a rewritten link and pause one recipient. Check membership loss, attachment access and single delivery per eligible recipient.

## Phase 5: US3 — Share one tile with the board (P2)

**Goal** — A signed-out bookmark follows a tile through edits until its authority ends.

- [ ] T020 [P] [US3] Persist links and atomic view accounting in `db/migrate/20261224000300_create_dashboard_links.rb` and `app/models/discourse_data_explorer/public_tile_link.rb` per [data-model.md](data-model.md) Public tile link.stable tile ID, Public tile link.issuing manager, Public tile link.random credential digest, Public tile link.optional expiration, Public tile link.revoked time and Public tile link.successful-page-view counter.
- [ ] T021 [P] [US3] Build translated Sharing controls for creation, copy, expiry choice and revocation in `assets/javascripts/discourse/components/dashboard-tile-links.gjs` against the link contract.
- [ ] T022 [US3] Wire controls, routes and link issuance/revocation in `config/routes.rb` and `app/controllers/discourse_data_explorer/tile_links_controller.rb`. Scope managers and nested IDs, apply the contract expiry choices/default, record activity and bind to stable tile identity and current authority generation.
- [ ] T023 [US3] Serve signed-out HTML and CSV from `app/controllers/discourse_data_explorer/shared_tiles_controller.rb` and `app/views/discourse_data_explorer/shared_tiles/show.html.erb`. Project current eligible snapshot, title and age, count only successful page views, use uniform unavailable responses, no-store/no-referrer and credential redaction.

**Independent check** — Open the same bookmark and CSV before and after rename and refresh, then after expiry, issuer authority loss and revocation. Verify content, view counts and withdrawal.

## Phase 6: US4 — Display a tile on the intranet (P2)

**Goal** — An authorized intranet page can display a tile with third-party cookies blocked.

- [ ] T024 [P] [US4] Store permissions, host-bound credentials and one-time grants in `db/migrate/20261224000400_create_dashboard_embeds.rb` and `app/models/discourse_data_explorer/embed_permission.rb`. Implement [data-model.md](data-model.md) Embed permission.tile, Embed permission.authorizer, Embed permission.enabled state, Embed permission.generation, Embed permission.server credential, Embed permission.per-frame challenges and Embed permission.single-use grants with their site, tile, host, parent URL and generation bindings.
- [ ] T025 [P] [US4] Implement frame-side challenge messaging and a cooperating parent integration in `assets/javascripts/discourse/lib/dashboard-embed-frame.js` and `assets/javascripts/discourse/lib/dashboard-embed-parent.js`. Check immediate parent/frame source and exact origin, keep server credentials on the intranet backend and support first-party member verification for Open in Discourse.
- [ ] T026 [US4] Add host integration credential provisioning/revocation for admins, manager tile enable/disable with activity, data-free frame shell, authenticated grant issue and atomic redemption in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb`. Require trusted CMS session/page authorization independently of referrer, check live host/path, generations and authority, constrain frame ancestors and return projected results only on verified redemption.
- [ ] T027 [US4] Add Sharing controls and a copyable 600×400 iframe with light/dark scheme in `assets/javascripts/discourse/components/dashboard-tile-embed.gjs`. Connect the shell in `app/views/discourse_data_explorer/dashboard_embeds/show.html.erb` and document the authenticated CMS backend exchange with a working integration example in `README.md`.

**Independent check** — Render both schemes on an approved path with cookies blocked. Copy the snippet to another host/path, replay the grant, remove the host and disable the tile. Verify only the authorized placement receives results.

## Phase 7: US5 — Move a dashboard from staging (P3)

**Goal** — Preview and replace a dashboard using destination-authorized definitions in one transaction.

- [ ] T028 [P] [US5] Implement destination admin review, persistence and revocation in `db/migrate/20261224000500_create_dashboard_import_approvals.rb` and `app/controllers/discourse_data_explorer/import_approvals_controller.rb`. Implement [data-model.md](data-model.md) Import approval.source-site identifier, Import approval.destination group, Import approval.exact reviewed definition, Import approval.approving admin, Import approval.timestamp, Import approval.revocation and Import approval.canonical definition fingerprint.
- [ ] T029 [P] [US5] Implement portable v1 serialization and parsing in `lib/discourse_data_explorer/dashboard_document.rb`. Use the contract's filename, exact definition/declarations, refs, coordinates, dimensions and saved values. Allowlist document fields and validate version, parameters, shapes, coverage, uniqueness, bounds and capacity with tile-specific errors.
- [ ] T030 [US5] Implement side-effect-free preview and atomic replacement in `app/services/discourse_data_explorer/import_dashboard.rb`. Match unique authorized exact name/SQL and compatible declarations, compare complete approvals for missing definitions, and reject ambiguity. Under destination lock recheck input fingerprint, revision, authority and approvals, create approved tagged reports/shares, attribute importer, replace layout, retire old tile dependencies, preserve dashboard subscriptions and log activity. Queue refresh only after commit.
- [ ] T031 [US5] Connect export, preview, confirm and admin approval routes in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb`. Provide admin approval controls and translated manager download/upload, tile-level reuse/create list, cancel, error and confirmation UI in `assets/javascripts/discourse/components/dashboard-transfer.gjs`.

**Independent check** — Transfer two tiles, reusing one report and creating one preapproved report. Cancel a preview, invalidate the second tile, and race confirmation against an edit. Check zero partial writes, retained dashboard subscriptions and retired old tile grants.

## Phase 8: Polish and cross-cutting verification

- [ ] T032 Complete measurements in `lib/discourse_data_explorer/dashboard_metrics.rb` and `assets/javascripts/discourse/routes/group/reports/index.js` per [data-model.md](data-model.md) Activity and measurement.tile impressions, Activity and measurement.weekly viewer identities and Activity and measurement.latency histograms. Separate browser render and server latency, refresh executions/failures and backlog age. Keep sensitive data out of metrics.
- [ ] T033 Run the plugin suites and all scenarios in `specs/001-report-dashboards/quickstart.md` (repository root). Check legacy paths, tenant isolation, in-flight revocation across channels, concurrency and keyboard access. Measure 100 populated 12-tile loads for p95 below 400 ms and zero report executions. Run repository lint on changed implementation files.
- [ ] T034 Collect release evidence using `specs/001-report-dashboards/quickstart.md` (repository root). Before beta, observe leads completing the four workflows and verify zero withdrawn disclosures. Compare Lumen's matched four-week run counts, weekly viewers and admin time diaries against the 50% displacement and 80% hours-reduction targets toward GA.

## Dependencies and parallel execution

Setup → foundation → US1 (MVP) → US2, US3 and US4 → US5 integration → final verification. US2–US4 consume the same authority and snapshot interfaces and can ship separately. US5 parsing and approval work can start after US1. Verify replacement against every installed channel before closing US5. Coordinate edits to shared routes, locale catalogs and the Reports template.

| Story | Parallel example |
| --- | --- |
| US1 | T008 tile writes and T009 worker can proceed after T007. |
| US2 | T013 persistence and T014 calendar calculation use separate files and the agreed schedule contract. |
| US3 | T020 storage and T021 controls can proceed against the link contract. |
| US4 | T024 persistence and T025 browser messaging can proceed against the grant contract. |
| US5 | T028 approval handling and T029 portable document handling meet in T030. |

## Implementation strategy

Deliver Phases 1–3 first. Validate the member's morning read and the manager's layout changes before enabling the MVP for a group. Add scheduled delivery, signed-out links and verified embeds as separately checked increments. Exercise transfer against the completed tile lifecycle, then use Phase 8 for release validation and adoption measurement.
